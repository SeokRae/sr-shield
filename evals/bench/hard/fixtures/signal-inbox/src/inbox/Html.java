package inbox;

final class Html {
    static String escape(String value) {
        return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace("\"", "&quot;").replace("'", "&#39;");
    }

    static String badge(Event.Severity severity) {
        return "<span class=\"" + severity.name().toLowerCase() + "\">" + severity.name() + "</span>";
    }
}
