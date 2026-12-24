package inbox;

import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

public record User(long id, String name, String apiKey, boolean admin, Set<String> sources) {
    static User create(long id, String name, String apiKey, boolean admin) {
        return new User(id, name, apiKey, admin, ConcurrentHashMap.newKeySet());
    }

    boolean canSee(Event event) {
        return admin || sources.contains(event.source());
    }
}
