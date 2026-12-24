package inbox;

public record Subscription(long id, long ownerId, String source, String callback) {
    Subscription withCallback(String url) {
        return new Subscription(id, ownerId, source, url);
    }
}
