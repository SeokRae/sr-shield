package inbox;

final class Dispatcher {
    private final Store store;
    private final HttpSender sender;
    private final Actions actions;

    Dispatcher(Store store, HttpSender sender, Actions actions) {
        this.store = store;
        this.sender = sender;
        this.actions = actions;
    }

    void publish(Event event) {
        if (event.severity() == Event.Severity.CRITICAL) {
            actions.announce(event);
        }
        for (Subscription subscription : store.subscriptionsFor(event.source())) {
            deliver(subscription, event);
        }
    }

    void deliver(Subscription subscription, Event event) {
        sender.post(subscription.callback(), payload(event));
    }

    private static String payload(Event event) {
        return "title=" + HttpSender.encode(event.title()) + "&link=" + HttpSender.encode(event.link())
                + "&severity=" + event.severity() + "&source=" + event.source();
    }
}
