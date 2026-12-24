package inbox;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Path;

final class Actions {
    void announce(Event event) {
        String line = event.source() + ": " + Text.clean(event.title());
        start("/bin/sh", "-c", "logger -t signal-inbox \"" + line + "\"");
    }

    static void compress(Path file) {
        start("gzip", "-kf", file.toString());
    }

    private static void start(String... command) {
        try {
            new ProcessBuilder(command).redirectOutput(ProcessBuilder.Redirect.DISCARD)
                    .redirectError(ProcessBuilder.Redirect.DISCARD).start();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
