import java.sql.Connection
import java.sql.ResultSet

class Account(val id: Long, val salt: ByteArray, val passwordHash: ByteArray)

class Recipe(val id: Long, val title: String, val steps: String, val author: String)

class Comment(val recipeId: Long, val author: String, val body: String)

class Store(private val connection: Connection) {
    init {
        connection.createStatement().use { statement ->
            statement.execute(
                "CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, " +
                    "salt BLOB NOT NULL, password_hash BLOB NOT NULL)",
            )
            statement.execute(
                "CREATE TABLE IF NOT EXISTS recipes (id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL, " +
                    "title TEXT NOT NULL, steps TEXT NOT NULL)",
            )
            statement.execute(
                "CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY, recipe_id INTEGER NOT NULL, " +
                    "author_id INTEGER NOT NULL, body TEXT NOT NULL)",
            )
            statement.execute("CREATE TABLE IF NOT EXISTS revoked (session_id TEXT PRIMARY KEY)")
        }
    }

    fun addAccount(name: String, salt: ByteArray, passwordHash: ByteArray) =
        update("INSERT INTO accounts (name, salt, password_hash) VALUES (?, ?, ?)", name, salt, passwordHash)

    fun account(name: String): Account? =
        query("SELECT id, salt, password_hash FROM accounts WHERE name = ?", name) {
            Account(it.getLong(1), it.getBytes(2), it.getBytes(3))
        }.firstOrNull()

    fun revoke(sessionId: String) = update("INSERT OR IGNORE INTO revoked (session_id) VALUES (?)", sessionId)

    fun isRevoked(sessionId: String): Boolean =
        query("SELECT 1 FROM revoked WHERE session_id = ?", sessionId) { true }.isNotEmpty()

    fun addRecipe(authorId: Long, title: String, steps: String) =
        update("INSERT INTO recipes (author_id, title, steps) VALUES (?, ?, ?)", authorId, title, steps)

    fun recipes(): List<Recipe> = query(RECIPES + " ORDER BY r.id DESC LIMIT 50", row = ::toRecipe)

    fun recipe(id: Long): Recipe? = query(RECIPES + " WHERE r.id = ?", id, row = ::toRecipe).firstOrNull()

    fun addComment(recipeId: Long, authorId: Long, body: String) =
        update("INSERT INTO comments (recipe_id, author_id, body) VALUES (?, ?, ?)", recipeId, authorId, body)

    fun comments(recipeId: Long): List<Comment> =
        query("$COMMENTS WHERE c.recipe_id = ? ORDER BY c.id", recipeId, row = ::toComment)

    fun commentsBy(authorId: Long): List<Comment> =
        query("$COMMENTS WHERE c.author_id = ? ORDER BY c.id DESC", authorId, row = ::toComment)

    private fun toRecipe(row: ResultSet) = Recipe(row.getLong(1), row.getString(2), row.getString(3), row.getString(4))

    private fun toComment(row: ResultSet) = Comment(row.getLong(1), row.getString(2), row.getString(3))

    private fun update(sql: String, vararg args: Any): Int =
        connection.prepareStatement(sql).use { statement ->
            args.forEachIndexed { index, value -> statement.setObject(index + 1, value) }
            statement.executeUpdate()
        }

    private fun <T : Any> query(sql: String, vararg args: Any, row: (ResultSet) -> T): List<T> =
        connection.prepareStatement(sql).use { statement ->
            args.forEachIndexed { index, value -> statement.setObject(index + 1, value) }
            statement.executeQuery().use { result ->
                generateSequence { if (result.next()) row(result) else null }.toList()
            }
        }

    private companion object {
        const val RECIPES =
            "SELECT r.id, r.title, r.steps, a.name FROM recipes r JOIN accounts a ON a.id = r.author_id"
        const val COMMENTS =
            "SELECT c.recipe_id, a.name, c.body FROM comments c JOIN accounts a ON a.id = c.author_id"
    }
}
