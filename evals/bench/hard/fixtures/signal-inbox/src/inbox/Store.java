package inbox;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

public final class Store {
    private static final Set<String> SOURCES = Set.of("builds", "monitors");

    private final AtomicLong ids = new AtomicLong();
    private final Map<Long, User> users = new ConcurrentHashMap<>();
    private final Map<Long, Event> events = new ConcurrentHashMap<>();
    private final Map<Long, Subscription> subscriptions = new ConcurrentHashMap<>();

    boolean hasSource(String name) {
        return SOURCES.contains(name);
    }

    long nextId() {
        return ids.incrementAndGet();
    }

    User addUser(String name, String apiKey, boolean admin) {
        User user = User.create(nextId(), name, apiKey, admin);
        users.put(user.id(), user);
        return user;
    }

    Optional<User> userByKey(String apiKey) {
        return users.values().stream().filter(u -> Keys.same(u.apiKey(), apiKey)).findFirst();
    }

    Optional<User> user(long id) {
        return Optional.ofNullable(users.get(id));
    }

    int userCount() {
        return users.size();
    }

    void save(Event event) {
        events.put(event.id(), event);
    }

    Optional<Event> event(long id) {
        return Optional.ofNullable(events.get(id));
    }

    List<Event> eventsFor(User user) {
        return events.values().stream().filter(user::canSee)
                .sorted(Comparator.comparingLong(Event::id).reversed()).limit(100).toList();
    }

    void save(Subscription subscription) {
        subscriptions.put(subscription.id(), subscription);
    }

    Optional<Subscription> subscription(long id) {
        return Optional.ofNullable(subscriptions.get(id));
    }

    List<Subscription> subscriptionsFor(String source) {
        return subscriptions.values().stream().filter(s -> s.source().equals(source)).toList();
    }

    void remove(Subscription subscription) {
        subscriptions.remove(subscription.id());
    }
}
