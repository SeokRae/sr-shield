package inbox;

import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Map;

final class WebhookHandler {
    private final Store store;
    private final Archive archive;
    private final Dispatcher dispatcher;

    WebhookHandler(Store store, Archive archive, Dispatcher dispatcher) {
        this.store = store;
        this.archive = archive;
        this.dispatcher = dispatcher;
    }

    Response single(Request request, String sourceName) {
        String source = sourceName.toLowerCase(Locale.ROOT);
        if (!store.hasSource(source)) {
            return Response.notFound();
        }
        Event event = accept(source, request.form());
        return Response.text(202, Long.toString(event.id()));
    }

    Response batch(Request request, String sourceName) {
        String source = sourceName.toLowerCase(Locale.ROOT);
        if (!store.hasSource(source)) {
            return Response.notFound();
        }
        long count = new String(request.body(), StandardCharsets.UTF_8).lines().limit(100)
                .filter(line -> !line.isBlank())
                .map(line -> accept(source, Request.decode(line)))
                .count();
        return Response.text(202, Long.toString(count));
    }

    private Event accept(String source, Map<String, String> fields) {
        long id = store.nextId();
        String attachment = archive.keep(fields.get("attachmentName"), fields.get("attachment"));
        Event event = new Event(id, source, limit(fields.getOrDefault("title", "(no title)")),
                limit(fields.getOrDefault("link", "")), Event.Severity.of(fields.get("severity")), attachment);
        store.save(event);
        dispatcher.publish(event);
        return event;
    }

    private static String limit(String text) {
        return text.length() > 300 ? text.substring(0, 300) : text;
    }
}
