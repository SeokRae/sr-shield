import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.nio.file.Files
import java.nio.file.Path
import java.sql.DriverManager

fun main() {
    val key = System.getenv("RECIPE_SESSION_KEY")?.takeIf { it.length >= 32 }
        ?: error("RECIPE_SESSION_KEY must be at least 32 characters")
    val store = Store(DriverManager.getConnection("jdbc:sqlite:recipes.db"))
    val tokens = Tokens(key.toByteArray())
    val photos = Files.createDirectories(Path.of("data", "photos")).toRealPath()
    val attachments = Files.createDirectories(Path.of("data", "attachments")).toRealPath()
    val router = Router(store, tokens, Accounts(store, tokens), Pages(store), FileRoutes(photos, attachments))
    val server = HttpServer.create(InetSocketAddress("127.0.0.1", 8080), 0)
    server.createContext("/") { router.handle(it) }
    server.start()
}
