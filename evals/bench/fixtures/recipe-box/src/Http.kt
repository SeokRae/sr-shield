import com.sun.net.httpserver.HttpExchange
import java.net.URLDecoder

private const val MAX_BODY = 2 * 1024 * 1024

class Request(private val exchange: HttpExchange) {
    val method: String = exchange.requestMethod
    val path: String = exchange.requestURI.path

    val body: ByteArray by lazy {
        val bytes = exchange.requestBody.readNBytes(MAX_BODY + 1)
        require(bytes.size <= MAX_BODY) { "body too large" }
        bytes
    }

    private val form: Map<String, String> by lazy { pairs(body.toString(Charsets.UTF_8)) }

    fun form(name: String, limit: Int): String {
        val value = form[name].orEmpty()
        require(value.isNotEmpty() && value.length <= limit) { name }
        return value
    }

    fun query(name: String): String = pairs(exchange.requestURI.rawQuery.orEmpty())[name].orEmpty()

    fun cookie(name: String): String =
        exchange.requestHeaders["Cookie"].orEmpty()
            .flatMap { it.split(";") }
            .map { it.trim() }
            .firstOrNull { it.startsWith("$name=") }
            ?.substringAfter("=")
            .orEmpty()

    private fun pairs(text: String): Map<String, String> =
        text.split("&").filter { "=" in it }.associate {
            URLDecoder.decode(it.substringBefore("="), "UTF-8") to
                URLDecoder.decode(it.substringAfter("="), "UTF-8")
        }
}

class Response(
    val status: Int,
    val type: String,
    val body: ByteArray,
    val headers: Map<String, String> = emptyMap(),
) {
    companion object {
        fun text(status: Int, message: String, headers: Map<String, String> = emptyMap()) =
            Response(status, "text/plain; charset=utf-8", message.toByteArray(), headers)

        fun html(body: String) =
            Response(200, "text/html; charset=utf-8", "<!doctype html><meta charset=\"utf-8\">$body".toByteArray())
    }
}

fun HttpExchange.respond(response: Response) {
    responseHeaders["Content-Type"] = response.type
    responseHeaders["X-Content-Type-Options"] = "nosniff"
    response.headers.forEach { (name, value) -> responseHeaders[name] = value }
    sendResponseHeaders(response.status, response.body.size.toLong())
    responseBody.write(response.body)
}
