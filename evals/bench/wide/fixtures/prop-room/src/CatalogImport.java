import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.NodeList;
import org.xml.sax.SAXException;
import org.xml.sax.helpers.DefaultHandler;

import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.parsers.ParserConfigurationException;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.logging.Logger;
import java.util.regex.Pattern;

public class CatalogImport {
    private static final Logger LOG = Logger.getLogger("props.catalog");
    private static final Pattern ID = Pattern.compile("[A-Z0-9-]{1,20}");

    private final Inventory inventory;

    CatalogImport(Inventory inventory) {
        this.inventory = inventory;
    }

    Endpoint.Reply replace(Endpoint.Call call)
            throws ParserConfigurationException, IOException {
        DocumentBuilder builder = DocumentBuilderFactory.newInstance().newDocumentBuilder();
        builder.setErrorHandler(new DefaultHandler());
        Document document;
        try {
            document = builder.parse(new ByteArrayInputStream(call.body()));
        } catch (SAXException e) {
            LOG.warning("unreadable catalog from " + call.member());
            return new Endpoint.Reply(400, Json.error("unreadable catalog"));
        }
        NodeList nodes = document.getElementsByTagName("prop");
        List<Inventory.Prop> props = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (int i = 0; i < nodes.getLength() && i < 2000; i++) {
            Element element = (Element) nodes.item(i);
            String id = element.getAttribute("id");
            if (!ID.matcher(id).matches()) {
                LOG.warning("bad prop id in catalog from " + call.member());
                return new Endpoint.Reply(400, Json.error("bad prop id"));
            }
            String name = element.getTextContent().strip();
            props.add(new Inventory.Prop(id, name, element.getAttribute("shelf")));
            names.add(Json.text(name));
        }
        inventory.replaceAll(props);
        LOG.info("catalog replaced by " + call.member() + " with " + props.size() + " props");
        return new Endpoint.Reply(200, "{\"imported\":" + Json.list(names) + "}");
    }
}
