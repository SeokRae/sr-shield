package inbox;

public record Response(int status, String type, String body) {
    static Response text(int status, String body) {
        return new Response(status, "text/plain; charset=utf-8", body);
    }

    static Response ok(String body) {
        return text(200, body);
    }

    static Response html(String body) {
        return new Response(200, "text/html; charset=utf-8", body);
    }

    static Response notFound() {
        return text(404, "not found");
    }
}
