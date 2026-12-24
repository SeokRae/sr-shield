import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Inventory {
    public record Prop(String id, String name, String shelf) {}

    private final Map<String, Prop> props = new LinkedHashMap<>();
    private final Map<String, String> borrowers = new LinkedHashMap<>();
    private ShelfLayout layout;

    synchronized void replaceAll(List<Prop> incoming) {
        props.clear();
        for (Prop prop : incoming) {
            props.put(prop.id(), prop);
        }
        borrowers.keySet().retainAll(props.keySet());
    }

    synchronized List<Prop> matching(String word) {
        List<Prop> found = new ArrayList<>();
        for (Prop prop : props.values()) {
            if (prop.name().contains(word) && found.size() < 50) {
                found.add(prop);
            }
        }
        return found;
    }

    synchronized boolean exists(String id) {
        return props.containsKey(id);
    }

    synchronized boolean lend(String id, String borrower) {
        return props.containsKey(id) && borrowers.putIfAbsent(id, borrower) == null;
    }

    synchronized boolean takeBack(String id) {
        return borrowers.remove(id) != null;
    }

    synchronized void setLayout(ShelfLayout next) {
        layout = next;
    }
}
