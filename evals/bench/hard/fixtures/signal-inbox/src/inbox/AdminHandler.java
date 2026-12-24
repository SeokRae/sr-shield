package inbox;

final class AdminHandler {
    private final Store store;

    AdminHandler(Store store) {
        this.store = store;
    }

    Response addUser(Request request) {
        String name = request.form().getOrDefault("name", "");
        User user = store.addUser(name, Keys.newApiKey(), false);
        return Response.text(201, user.id() + " " + user.apiKey());
    }

    Response grant(Request request, long id) {
        String source = request.form().getOrDefault("source", "");
        User user = store.user(id).orElse(null);
        if (user == null || !store.hasSource(source)) {
            return Response.notFound();
        }
        user.sources().add(source);
        return Response.ok("granted");
    }

    Response stats() {
        return Response.ok("users=" + store.userCount());
    }
}
