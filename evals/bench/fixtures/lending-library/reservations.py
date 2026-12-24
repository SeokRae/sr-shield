from web import id_field


def create_reservation(store, request, member):
    book_id = id_field(request.json(), "book_id")
    return 201, {"id": store.add_reservation(member["id"], book_id)}


def get_reservation(store, request, member, reservation_id):
    reservation = store.reservation_detail(member["id"], int(reservation_id))
    if reservation is None:
        return 404, {"error": "not found"}
    return 200, dict(reservation)
