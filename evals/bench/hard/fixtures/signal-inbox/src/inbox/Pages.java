package inbox;

final class Pages {
    private final Store store;

    Pages(Store store) {
        this.store = store;
    }

    Response dashboard(Request request) {
        StringBuilder rows = new StringBuilder();
        for (Event event : store.eventsFor(request.user())) {
            rows.append(row(event));
        }
        String heading = Html.escape(request.user().name());
        return Response.html("<!doctype html><meta charset=\"utf-8\"><title>inbox</title><h1>" + heading
                + "</h1><table>" + rows + "</table>");
    }

    private String row(Event event) {
        String title = Html.escape(event.title());
        String cell = event.link().isEmpty()
                ? title
                : "<a href=\"" + Html.escape(event.link()) + "\">" + title + "</a>";
        return "<tr><td>" + Html.badge(event.severity()) + "</td><td>" + cell + "</td></tr>";
    }
}
