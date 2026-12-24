import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.ObjectInputFilter;
import java.io.ObjectInputStream;
import java.util.logging.Logger;

public class LayoutRestore {
    private static final Logger LOG = Logger.getLogger("props.layout");

    private static final ObjectInputFilter ONLY_LAYOUT = ObjectInputFilter.Config.createFilter(
            "maxbytes=65536;maxdepth=4;maxrefs=2000;maxarray=600;"
                    + "ShelfLayout;ShelfLayout$Slot;java.util.ArrayList;java.lang.Object;!*");

    private final Inventory inventory;

    LayoutRestore(Inventory inventory) {
        this.inventory = inventory;
    }

    Endpoint.Reply restore(Endpoint.Call call) {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(call.body()))) {
            in.setObjectInputFilter(ONLY_LAYOUT);
            if (!(in.readObject() instanceof ShelfLayout layout) || !layout.complete()) {
                LOG.warning("unexpected layout content from " + call.member());
                return new Endpoint.Reply(400, Json.error("not a layout file"));
            }
            inventory.setLayout(layout);
            LOG.info("layout restored by " + call.member());
            return new Endpoint.Reply(200, "{\"slots\":" + layout.slots().size() + "}");
        } catch (IOException | ClassNotFoundException | RuntimeException e) {
            LOG.warning("rejected layout file from " + call.member());
            return new Endpoint.Reply(400, Json.error("not a layout file"));
        }
    }
}
