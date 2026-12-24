package inbox;

import java.nio.file.Path;
import java.util.Map;
import java.util.Set;

public record Config(int port, String adminKey, Map<String, String> signingSecrets, Path archive,
                     Set<String> callbackHosts) {
    static Config fromEnv(Map<String, String> env) {
        return new Config(
                Integer.parseInt(env.getOrDefault("PORT", "8082")),
                require(env, "ADMIN_KEY"),
                Map.of("builds", require(env, "BUILDS_SECRET"), "monitors", require(env, "MONITORS_SECRET")),
                Path.of(env.getOrDefault("ARCHIVE_DIR", "archive")).toAbsolutePath().normalize(),
                Set.of("hooks.example.org", "chat.example.org"));
    }

    private static String require(Map<String, String> env, String name) {
        String value = env.get(name);
        if (value == null || value.length() < 16) {
            throw new IllegalStateException(name + " must be at least 16 characters");
        }
        return value;
    }
}
