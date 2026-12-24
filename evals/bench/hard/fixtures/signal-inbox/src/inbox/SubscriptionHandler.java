package inbox;

import java.util.function.Function;

final class SubscriptionHandler {
    private final Store store;
    private final UrlPolicy policy;
    private final Dispatcher dispatcher;

    SubscriptionHandler(Store store, UrlPolicy policy, Dispatcher dispatcher) {
        this.store = store;
        this.policy = policy;
        this.dispatcher = dispatcher;
    }

    Response create(Request request) {
        String source = request.form().getOrDefault("source", "");
        if (!request.user().sources().contains(source)) {
            return Response.text(403, "forbidden");
        }
        Subscription subscription = new Subscription(store.nextId(), request.user().id(), source,
                policy.check(request.form().get("callback")));
        store.save(subscription);
        return Response.text(201, Long.toString(subscription.id()));
    }

    Response test(Request request) {
        String url = policy.check(request.form().get("callback"));
        Event sample = new Event(0, "builds", "test delivery", "", Event.Severity.INFO, "");
        dispatcher.deliver(new Subscription(0, request.user().id(), "builds", url), sample);
        return Response.ok("sent");
    }

    Response update(Request request, long id) {
        return own(request, id, subscription -> {
            String callback = request.form().getOrDefault("callback", subscription.callback());
            store.save(subscription.withCallback(callback));
            return Response.ok("saved");
        });
    }

    Response delete(Request request, long id) {
        return own(request, id, subscription -> {
            store.remove(subscription);
            return Response.ok("deleted");
        });
    }

    private Response own(Request request, long id, Function<Subscription, Response> then) {
        return store.subscription(id).filter(s -> s.ownerId() == request.user().id())
                .map(then).orElseGet(Response::notFound);
    }
}
