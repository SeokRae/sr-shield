def search(store, request, member):
    keyword = request.param("q")[:100]
    order = request.param("order", "title")
    rows = store.search_books(keyword, order)
    return 200, {"books": [dict(row) for row in rows]}


def by_author(store, request, member):
    author = request.param("name")[:100]
    sort = request.param("sort", "title")
    rows = store.books_by_author(author, sort)
    return 200, {"books": [dict(row) for row in rows]}
