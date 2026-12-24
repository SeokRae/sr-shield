package inbox;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.HexFormat;
import java.util.Map;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

final class Signatures {
    private final Map<String, String> secrets;

    Signatures(Map<String, String> secrets) {
        this.secrets = secrets;
    }

    boolean required(String source) {
        return secrets.containsKey(source);
    }

    boolean matches(String source, byte[] body, String header) {
        return Keys.same("sha256=" + sign(secrets.get(source), body), header);
    }

    static String sign(String secret, byte[] body) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(body));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }
}
