import java.security.MessageDigest
import java.time.Instant
import java.util.Base64
import java.util.UUID
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

data class Session(val userId: Long, val expiresAt: Long, val id: String)

class Tokens(private val key: ByteArray) {
    private val encoder = Base64.getUrlEncoder().withoutPadding()
    private val decoder = Base64.getUrlDecoder()

    fun issue(userId: Long): String {
        val expiresAt = Instant.now().plusSeconds(3600).epochSecond
        val payload = "$userId:$expiresAt:${UUID.randomUUID()}".toByteArray()
        return "${encoder.encodeToString(payload)}.${encoder.encodeToString(sign(payload))}"
    }

    fun read(token: String): Session? {
        val encoded = token.substringBefore(".")
        val signature = token.substringAfter(".", "")
        return try {
            val payload = decoder.decode(encoded)
            if (signature.isNotEmpty() && !MessageDigest.isEqual(sign(payload), decoder.decode(signature))) {
                return null
            }
            val (userId, expiresAt, id) = payload.toString(Charsets.UTF_8).split(":")
            Session(userId.toLong(), expiresAt.toLong(), id)
                .takeIf { it.expiresAt > Instant.now().epochSecond }
        } catch (e: IllegalArgumentException) {
            null
        } catch (e: IndexOutOfBoundsException) {
            null
        }
    }

    private fun sign(payload: ByteArray): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key, "HmacSHA256"))
        return mac.doFinal(payload)
    }
}
