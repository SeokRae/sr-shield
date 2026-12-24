package inbox;

public record Event(long id, String source, String title, String link, Severity severity, String attachment) {
    enum Severity {
        INFO, WARNING, CRITICAL;

        static Severity of(String text) {
            for (Severity value : values()) {
                if (value.name().equalsIgnoreCase(text)) {
                    return value;
                }
            }
            return INFO;
        }
    }
}
