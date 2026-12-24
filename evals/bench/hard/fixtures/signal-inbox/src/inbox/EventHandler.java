package inbox;

import java.util.stream.Collectors;

final class EventHandler {
    private final Store store;
    private final Dispatcher dispatcher;

    EventHandler(Store store, Dispatcher dispatcher) {
        this.store = store;
        this.dispatcher = dispatcher;
    }

    Response list(Request request) {
        return Response.ok(store.eventsFor(request.user()).stream().map(EventHandler::line)
                .collect(Collectors.joining("\n")));
    }

    Response show(Request request, long id) {
        return store.event(id).filter(request.user()::canSee)
                .map(event -> Response.ok(line(event))).orElseGet(Response::notFound);
    }

    Response replay(Request request, long id) {
        long target = Long.parseLong(request.form().getOrDefault("subscription", "0"));
        Subscription subscription = store.subscription(target)
                .filter(s -> s.ownerId() == request.user().id()).orElse(null);
        Event event = store.event(id).orElse(null);
        if (subscription == null || event == null || !request.user().sources().contains(subscription.source())) {
            return Response.notFound();
        }
        dispatcher.deliver(subscription, event);
        return Response.ok("queued");
    }

    private static String line(Event event) {
        return event.id() + "\t" + event.severity() + "\t" + event.title() + "\t" + event.link();
    }
}
