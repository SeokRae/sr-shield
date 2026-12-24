import com.sun.net.httpserver.HttpsConfigurator;
import com.sun.net.httpserver.HttpsServer;

import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyStore;
import java.util.concurrent.Executors;

public class Main {
    public static void main(String[] args) throws Exception {
        System.setProperty("sun.net.httpserver.maxReqTime", "10");
        Inventory inventory = new Inventory();
        Auth auth = new Auth(Path.of(System.getenv("KEYS_FILE")));
        CatalogImport imports = new CatalogImport(inventory);
        LayoutRestore layouts = new LayoutRestore(inventory);
        LoanDesk desk = new LoanDesk(inventory);

        HttpsServer server = HttpsServer.create(new InetSocketAddress(8443), 50);
        server.setHttpsConfigurator(new HttpsConfigurator(tls()));
        server.createContext("/props", new Endpoint(auth, "GET", desk::search));
        server.createContext("/loans", new Endpoint(auth, "POST", desk::lend));
        server.createContext("/returns", new Endpoint(auth, "POST", desk::takeBack));
        server.createContext("/catalog", new Endpoint(auth, "POST", imports::replace));
        server.createContext("/layout", new Endpoint(auth, "POST", layouts::restore));
        server.setExecutor(Executors.newFixedThreadPool(8));
        server.start();
    }

    private static SSLContext tls() throws Exception {
        char[] password = System.getenv("KEYSTORE_PASSWORD").toCharArray();
        KeyStore store = KeyStore.getInstance("PKCS12");
        try (InputStream in = Files.newInputStream(Path.of(System.getenv("KEYSTORE")))) {
            store.load(in, password);
        }
        KeyManagerFactory keys = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        keys.init(store, password);
        SSLContext context = SSLContext.getInstance("TLS");
        context.init(keys.getKeyManagers(), null, null);
        return context;
    }
}
