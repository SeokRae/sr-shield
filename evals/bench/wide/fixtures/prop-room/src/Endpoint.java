import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;

import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.logging.Logger;

public class Endpoint implements HttpHandler {
    private static final Logger LOG = Logger.getLogger("props.http");
    private static final int MAX_BODY = 256 * 1024;

    public record Call(String member, String query, byte[] body) {}

    public record Reply(int status, String json) {}

    public interface Action {
        Reply run(Call call) throws Exception;
    }

    private final Auth auth;
    private final String method;
    private final Action action;

    Endpoint(Auth auth, String method, Action action) {
        this.auth = auth;
        this.method = method;
        this.action = action;
    }

    @Override
    public void handle(HttpExchange exchange) throws IOException {
        try (exchange) {
            send(exchange, answer(exchange));
        }
    }

    private Reply answer(HttpExchange exchange) {
        try {
            String member = auth.member(exchange.getRequestHeaders().getFirst("X-Api-Key"));
            if (member == null) {
                LOG.warning("authentication failed from " + exchange.getRemoteAddress().getAddress().getHostAddress());
                return new Reply(401, Json.error("unauthorized"));
            }
            LOG.info("authenticated " + member + " for " + exchange.getHttpContext().getPath());
            if (!auth.withinRate(member)) {
                LOG.warning("rate limit reached by " + member);
                return new Reply(429, Json.error("too many requests"));
            }
            if (!exchange.getRequestMethod().equals(method)) {
                return new Reply(405, Json.error("method not allowed"));
            }
            byte[] body = exchange.getRequestBody().readNBytes(MAX_BODY + 1);
            if (body.length > MAX_BODY) {
                LOG.warning("oversized body from " + member);
                return new Reply(413, Json.error("body too large"));
            }
            return action.run(new Call(member, exchange.getRequestURI().getRawQuery(), body));
        } catch (IllegalArgumentException e) {
            LOG.warning("rejected input: " + e.getClass().getSimpleName());
            return new Reply(400, Json.error("invalid request"));
        } catch (Exception e) {
            LOG.severe("request failed: " + e.getClass().getSimpleName());
            return new Reply(500, Json.error("internal error"));
        }
    }

    private void send(HttpExchange exchange, Reply reply) throws IOException {
        byte[] bytes = reply.json().getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
        exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        exchange.getResponseHeaders().set("Strict-Transport-Security", "max-age=31536000");
        exchange.sendResponseHeaders(reply.status(), bytes.length);
        try (OutputStream out = exchange.getResponseBody()) {
            out.write(bytes);
        }
    }
}
