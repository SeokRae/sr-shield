package inbox;

import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;

public final class Main {
    public static void main(String[] args) throws Exception {
        Config config = Config.fromEnv(System.getenv());
        Store store = new Store();
        store.addUser("admin", config.adminKey(), true);
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", config.port()), 0);
        server.createContext("/", new Router(config, store));
        server.start();
    }
}
