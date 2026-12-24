import com.sun.net.httpserver.HttpExchange

class Router(
    private val store: Store,
    private val tokens: Tokens,
    private val accounts: Accounts,
    private val pages: Pages,
    private val files: FileRoutes,
) {
    private val recipePath = Regex("/recipes/(\\d{1,18})")
    private val commentPath = Regex("/recipes/(\\d{1,18})/comments")

    fun handle(exchange: HttpExchange) {
        try {
            exchange.respond(route(Request(exchange)))
        } catch (e: IllegalArgumentException) {
            exchange.respond(Response.text(400, "bad request"))
        } catch (e: Exception) {
            exchange.respond(Response.text(500, "server error"))
        } finally {
            exchange.close()
        }
    }

    private fun route(request: Request): Response {
        val method = request.method
        val path = request.path
        if (method == "POST" && path == "/signup") return accounts.signUp(request)
        if (method == "POST" && path == "/login") return accounts.logIn(request)

        val session = tokens.read(request.cookie("session"))
        if (session == null || store.isRevoked(session.id)) return Response.text(401, "login required")
        val userId = session.userId

        val recipe = recipePath.matchEntire(path)
        val comment = commentPath.matchEntire(path)
        return when {
            method == "POST" && path == "/logout" -> accounts.logOut(session)
            method == "GET" && path == "/recipes" -> pages.recipeList()
            method == "POST" && path == "/recipes" -> pages.createRecipe(request, userId)
            method == "GET" && recipe != null -> pages.recipe(recipe.groupValues[1].toLong())
            method == "POST" && comment != null -> pages.createComment(request, userId, comment.groupValues[1].toLong())
            method == "GET" && path == "/my/comments" -> pages.myComments(userId)
            method == "POST" && path == "/photos" -> files.uploadPhoto(request)
            method == "GET" && path == "/photos" -> files.photo(request.query("name"))
            method == "GET" && path == "/attachments" -> files.attachment(request.query("name"))
            else -> Response.text(404, "not found")
        }
    }
}
