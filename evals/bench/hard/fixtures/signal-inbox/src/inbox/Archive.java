package inbox;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

final class Archive {
    private final Path base;

    Archive(Path base) {
        this.base = base;
    }

    String keep(String name, String content) {
        if (name == null || name.isBlank() || content == null) {
            return "";
        }
        Path target = base.resolve(name).normalize();
        if (!target.startsWith(base) || target.equals(base)) {
            throw new IllegalArgumentException("bad attachment name");
        }
        try {
            Files.createDirectories(target.getParent());
            Files.writeString(target, content, StandardCharsets.UTF_8);
            if (content.length() > 65_536) {
                Actions.compress(target);
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return base.relativize(target).toString();
    }
}
