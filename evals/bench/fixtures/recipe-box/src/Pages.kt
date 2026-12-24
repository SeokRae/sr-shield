private fun escape(value: String): String =
    value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\"", "&quot;")
        .replace("'", "&#39;")

class Pages(private val store: Store) {
    fun recipeList(): Response {
        val items = store.recipes().joinToString("") {
            "<li><a href=\"/recipes/${it.id}\">${escape(it.title)}</a> ${escape(it.author)}</li>"
        }
        return Response.html("<h1>Recipes</h1><ul>$items</ul>")
    }

    fun recipe(id: Long): Response {
        val recipe = store.recipe(id) ?: return Response.text(404, "not found")
        val comments = store.comments(id).joinToString("") {
            "<li><b>${escape(it.author)}</b> ${it.body}</li>"
        }
        return Response.html(
            "<h1>${escape(recipe.title)}</h1><p>${escape(recipe.author)}</p>" +
                "<pre>${escape(recipe.steps)}</pre><ul>$comments</ul>",
        )
    }

    fun myComments(userId: Long): Response {
        val items = store.commentsBy(userId).joinToString("") {
            "<li><a href=\"/recipes/${it.recipeId}\">recipe</a> ${escape(it.body)}</li>"
        }
        return Response.html("<h1>My comments</h1><ul>$items</ul>")
    }

    fun createRecipe(request: Request, userId: Long): Response {
        store.addRecipe(userId, request.form("title", 120), request.form("steps", 8000))
        return Response.text(201, "created")
    }

    fun createComment(request: Request, userId: Long, recipeId: Long): Response {
        store.recipe(recipeId) ?: return Response.text(404, "not found")
        store.addComment(recipeId, userId, request.form("body", 1000))
        return Response.text(201, "created")
    }
}
