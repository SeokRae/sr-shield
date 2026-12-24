import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

class Accounts(private val store: Store, private val tokens: Tokens) {
    private val random = SecureRandom()

    fun signUp(request: Request): Response {
        val name = request.form("name", 64)
        val password = request.form("password", 256)
        if (store.account(name) != null) return Response.text(409, "name taken")
        val salt = ByteArray(16).also(random::nextBytes)
        store.addAccount(name, salt, hash(password, salt))
        return Response.text(201, "created")
    }

    fun logIn(request: Request): Response {
        val name = request.form("name", 64)
        val password = request.form("password", 256)
        val account = store.account(name)
        if (account == null || !MessageDigest.isEqual(account.passwordHash, hash(password, account.salt))) {
            return Response.text(401, "invalid credentials")
        }
        val cookie = "session=${tokens.issue(account.id)}; HttpOnly; Secure; SameSite=Strict; Path=/"
        return Response.text(200, "ok", mapOf("Set-Cookie" to cookie))
    }

    fun logOut(session: Session): Response {
        store.revoke(session.id)
        return Response.text(200, "ok")
    }

    private fun hash(password: String, salt: ByteArray): ByteArray {
        val spec = PBEKeySpec(password.toCharArray(), salt, 600_000, 256)
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded
    }
}
