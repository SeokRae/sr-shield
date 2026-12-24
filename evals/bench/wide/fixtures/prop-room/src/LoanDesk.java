import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.logging.Logger;

public class LoanDesk {
    private static final Logger LOG = Logger.getLogger("props.loans");

    private final Inventory inventory;

    LoanDesk(Inventory inventory) {
        this.inventory = inventory;
    }

    Endpoint.Reply search(Endpoint.Call call) {
        String word = Forms.parse(call.query()).getOrDefault("q", "");
        List<String> rows = inventory.matching(word).stream()
                .map(p -> "{\"id\":" + Json.text(p.id()) + ",\"name\":" + Json.text(p.name())
                        + ",\"shelf\":" + Json.text(p.shelf()) + "}")
                .toList();
        return new Endpoint.Reply(200, Json.list(rows));
    }

    Endpoint.Reply lend(Endpoint.Call call) {
        Map<String, String> form = Forms.parse(new String(call.body(), StandardCharsets.UTF_8));
        String id = form.getOrDefault("prop", "");
        String borrower = form.getOrDefault("borrower", "").strip();
        if (borrower.isEmpty() || borrower.length() > 80 || !inventory.exists(id)) {
            LOG.warning("invalid loan request by " + call.member());
            return new Endpoint.Reply(400, Json.error("invalid loan"));
        }
        if (!inventory.lend(id, borrower)) {
            return new Endpoint.Reply(409, Json.error("already on loan"));
        }
        LOG.info("loan by " + call.member() + ": prop " + id + " to " + borrower);
        return new Endpoint.Reply(201, "{\"lent\":true}");
    }

    Endpoint.Reply takeBack(Endpoint.Call call) {
        Map<String, String> form = Forms.parse(new String(call.body(), StandardCharsets.UTF_8));
        String id = form.getOrDefault("prop", "");
        String remark = form.getOrDefault("remark", "");
        if (remark.length() > 200 || !inventory.takeBack(id)) {
            LOG.warning("invalid return request by " + call.member());
            return new Endpoint.Reply(400, Json.error("invalid return"));
        }
        String flat = remark.replaceAll("[\\p{Cc}\\u2028\\u2029]", " ");
        LOG.info("return by " + call.member() + ": prop " + id + " remark \"" + flat.replace("\"", "'") + "\"");
        return new Endpoint.Reply(200, "{\"returned\":true}");
    }
}
