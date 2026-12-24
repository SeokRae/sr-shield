package inbox;

import java.net.URI;
import java.util.Set;

final class UrlPolicy {
    private final Set<String> hosts;

    UrlPolicy(Set<String> hosts) {
        this.hosts = hosts;
    }

    String check(String text) {
        URI uri = URI.create(text == null ? "" : text);
        if (!"https".equals(uri.getScheme()) || uri.getHost() == null || !hosts.contains(uri.getHost())
                || uri.getUserInfo() != null || uri.getPort() != -1) {
            throw new IllegalArgumentException("callback not allowed");
        }
        return uri.toString();
    }
}
