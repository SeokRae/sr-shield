import java.io.Serializable;
import java.util.List;

public record ShelfLayout(List<Slot> slots) implements Serializable {
    public record Slot(String shelf, int row, int column) implements Serializable {}

    boolean complete() {
        if (slots == null || slots.size() > 500) {
            return false;
        }
        for (Object slot : slots) {
            if (!(slot instanceof Slot)) {
                return false;
            }
        }
        return true;
    }
}
