package inbox;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.BiFunction;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class Router implements HttpHandler {
    private static final int LIMIT = 1_000_000;
    private static final Pattern SIGNED = Pattern.compile("/hooks/([A-Za-z]{1,32})");

    private record Route(String method, Pattern path, BiFunction<Request, Matcher, Response> action) {
    }

    private final Store store;
    private final Sessions sessions = new Sessions();
    private final Signatures signatures;
    private final List<Route> routes;

    Router(Config config, Store store) {
        this.store = store;
        this.signatures = new Signatures(config.signingSecrets());
        Archive archive = new Archive(config.archive());
        UrlPolicy policy = new UrlPolicy(config.callbackHosts());
        Dispatcher dispatcher = new Dispatcher(store, new HttpSender(), new Actions());
        WebhookHandler hooks = new WebhookHandler(store, archive, dispatcher);
        EventHandler events = new EventHandler(store, dispatcher);
        SubscriptionHandler subs = new SubscriptionHandler(store, policy, dispatcher);
        AdminHandler admin = new AdminHandler(store);
        Pages pages = new Pages(store);
        this.routes = List.of(
                route("POST", "/hooks/([A-Za-z]{1,32})", (r, m) -> hooks.single(r, m.group(1))),
                route("POST", "/hooks/([A-Za-z]{1,32})/batch", (r, m) -> hooks.batch(r, m.group(1))),
                route("POST", "/session", (r, m) -> Response.ok(sessions.issue(r.user()))),
                route("GET", "/events", (r, m) -> events.list(r)),
                route("GET", "/events/(\\d{1,12})", (r, m) -> events.show(r, id(m))),
                route("POST", "/events/(\\d{1,12})/replay", (r, m) -> events.replay(r, id(m))),
                route("GET", "/dashboard", (r, m) -> pages.dashboard(r)),
                route("POST", "/subscriptions", (r, m) -> subs.create(r)),
                route("POST", "/subscriptions/test", (r, m) -> subs.test(r)),
                route("PATCH", "/subscriptions/(\\d{1,12})", (r, m) -> subs.update(r, id(m))),
                route("DELETE", "/subscriptions/(\\d{1,12})", (r, m) -> subs.delete(r, id(m))),
                route("POST", "/admin/users", (r, m) -> admin.addUser(r)),
                route("POST", "/admin/users/(\\d{1,12})/sources", (r, m) -> admin.grant(r, id(m))),
                route("GET", "/admin/stats", (r, m) -> admin.stats()));
    }

    private static Route route(String method, String path, BiFunction<Request, Matcher, Response> action) {
        return new Route(method, Pattern.compile(path), action);
    }

    private static long id(Matcher matcher) {
        return Long.parseLong(matcher.group(1));
    }

    @Override
    public void handle(HttpExchange exchange) throws IOException {
        Response response;
        try {
            byte[] body = exchange.getRequestBody().readNBytes(LIMIT + 1);
            Map<String, String> headers = new HashMap<>();
            exchange.getRequestHeaders().forEach((k, v) -> headers.put(k.toLowerCase(), v.get(0)));
            Request request = new Request(exchange.getRequestMethod(), exchange.getRequestURI().getPath(),
                    headers, body, null);
            response = body.length > LIMIT ? Response.text(413, "too large") : dispatch(request);
        } catch (IllegalArgumentException e) {
            response = Response.text(400, "bad request");
        }
        byte[] bytes = response.body().getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", response.type());
        exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        exchange.sendResponseHeaders(response.status(), bytes.length);
        exchange.getResponseBody().write(bytes);
        exchange.close();
    }

    Response dispatch(Request request) {
        for (Route route : routes) {
            Matcher matcher = route.path().matcher(request.path());
            if (!route.method().equals(request.method()) || !matcher.matches()) {
                continue;
            }
            if (request.path().startsWith("/hooks/")) {
                return verified(request) ? route.action().apply(request, matcher) : Response.text(401, "bad signature");
            }
            User user = signedIn(request).orElse(null);
            if (user == null) {
                return Response.text(401, "key required");
            }
            if (request.path().startsWith("/admin/") && !user.admin()) {
                return Response.text(403, "forbidden");
            }
            return route.action().apply(request.as(user), matcher);
        }
        return Response.notFound();
    }

    private boolean verified(Request request) {
        Matcher signed = SIGNED.matcher(request.path());
        if (!signed.matches() || !signatures.required(signed.group(1))) {
            return true;
        }
        return signatures.matches(signed.group(1), request.body(), request.header("x-signature"));
    }

    private Optional<User> signedIn(Request request) {
        String key = request.header("x-api-key");
        if (!key.isEmpty()) {
            return store.userByKey(key);
        }
        for (String part : request.header("cookie").split(";")) {
            if (part.strip().startsWith("inbox_session=")) {
                return sessions.read(part.strip().substring("inbox_session=".length())).flatMap(store::user);
            }
        }
        return Optional.empty();
    }
}
