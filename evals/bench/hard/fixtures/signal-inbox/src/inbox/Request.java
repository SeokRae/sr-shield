package inbox;

import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

public record Request(String method, String path, Map<String, String> headers, byte[] body, User user) {
    Map<String, String> form() {
        return decode(new String(body, StandardCharsets.UTF_8));
    }

    static Map<String, String> decode(String text) {
        Map<String, String> values = new HashMap<>();
        for (String pair : text.split("&")) {
            int at = pair.indexOf('=');
            if (at > 0) {
                values.put(URLDecoder.decode(pair.substring(0, at), StandardCharsets.UTF_8),
                        URLDecoder.decode(pair.substring(at + 1), StandardCharsets.UTF_8));
            }
        }
        return values;
    }

    String header(String name) {
        return headers.getOrDefault(name.toLowerCase(), "");
    }

    Request as(User signedIn) {
        return new Request(method, path, headers, body, signedIn);
    }
}
