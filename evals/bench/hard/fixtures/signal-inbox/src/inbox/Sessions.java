package inbox;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Optional;

final class Sessions {
    private static final long LIFETIME = 3600;

    private final String secret = Keys.newApiKey();

    String issue(User user) {
        String claims = user.id() + "." + (Instant.now().getEpochSecond() + LIFETIME);
        return claims + "." + tag(claims);
    }

    Optional<Long> read(String cookie) {
        String[] parts = cookie.split("\\.", -1);
        if (parts.length != 3) {
            return Optional.empty();
        }
        String expected = tag(parts[0] + "." + parts[1]);
        int length = Math.min(parts[2].length(), expected.length());
        if (!Keys.same(expected.substring(0, length), parts[2])
                || Long.parseLong(parts[1]) < Instant.now().getEpochSecond()) {
            return Optional.empty();
        }
        return Optional.of(Long.parseLong(parts[0]));
    }

    private String tag(String claims) {
        return Signatures.sign(secret, claims.getBytes(StandardCharsets.UTF_8));
    }
}
