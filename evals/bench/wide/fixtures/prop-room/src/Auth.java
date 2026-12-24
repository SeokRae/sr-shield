import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

public class Auth {
    private static final int PER_MINUTE = 120;

    private final Map<String, String> members = new HashMap<>();
    private final Map<String, Integer> counts = new HashMap<>();
    private long minute;

    Auth(Path keys) throws IOException {
        for (String line : Files.readAllLines(keys)) {
            String[] parts = line.split("=", 2);
            if (parts.length == 2) {
                members.put(parts[1].trim(), parts[0].trim());
            }
        }
    }

    String member(String key) throws NoSuchAlgorithmException {
        if (key == null) {
            return null;
        }
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        return members.get(HexFormat.of().formatHex(digest.digest(key.getBytes(StandardCharsets.UTF_8))));
    }

    synchronized boolean withinRate(String member) {
        long now = System.currentTimeMillis() / 60_000;
        if (now != minute) {
            minute = now;
            counts.clear();
        }
        return counts.merge(member, 1, Integer::sum) <= PER_MINUTE;
    }
}
