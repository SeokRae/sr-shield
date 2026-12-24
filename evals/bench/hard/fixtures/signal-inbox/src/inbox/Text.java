package inbox;

import java.util.regex.Pattern;

final class Text {
    private static final Pattern SPECIAL = Pattern.compile("[;&|<>$\"'\\\\\\r\\n]");

    static String clean(String value) {
        return SPECIAL.matcher(value).replaceAll(" ").strip();
    }
}
