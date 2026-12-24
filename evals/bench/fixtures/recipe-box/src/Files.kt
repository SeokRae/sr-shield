import java.nio.file.Files
import java.nio.file.Path
import java.util.UUID

private val PNG = byteArrayOf(0x89.toByte(), 0x50, 0x4E, 0x47)
private val JPEG = byteArrayOf(0xFF.toByte(), 0xD8.toByte(), 0xFF.toByte())

class FileRoutes(private val photos: Path, private val attachments: Path) {
    fun uploadPhoto(request: Request): Response {
        val bytes = request.body
        val extension = when {
            bytes.startsWith(PNG) -> "png"
            bytes.startsWith(JPEG) -> "jpg"
            else -> return Response.text(415, "png or jpeg only")
        }
        val name = "${UUID.randomUUID()}.$extension"
        Files.write(photos.resolve(name), bytes)
        return Response.text(201, name)
    }

    fun photo(name: String): Response {
        val target = photos.resolve(name)
        if (!Files.isRegularFile(target)) return Response.text(404, "not found")
        return download(target)
    }

    fun attachment(name: String): Response {
        val target = attachments.resolve(name).normalize()
        if (!target.startsWith(attachments) || !Files.isRegularFile(target) || !target.toRealPath().startsWith(attachments)) {
            return Response.text(404, "not found")
        }
        return download(target)
    }

    private fun download(target: Path) =
        Response(200, "application/octet-stream", Files.readAllBytes(target), mapOf("Content-Disposition" to "attachment"))

    private fun ByteArray.startsWith(prefix: ByteArray) =
        size >= prefix.size && copyOf(prefix.size).contentEquals(prefix)
}
