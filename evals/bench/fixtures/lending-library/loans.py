from web import id_field


def list_loans(store, request, member):
    return 200, {"loans": [dict(row) for row in store.loans_of(member["id"])]}


def create_loan(store, request, member):
    book_id = id_field(request.json(), "book_id")
    return 201, {"id": store.add_loan(member["id"], book_id)}


def get_loan(store, request, member, loan_id):
    loan = store.loan_detail(int(loan_id))
    if loan is None:
        return 404, {"error": "not found"}
    return 200, dict(loan)


def return_loan(store, request, member, loan_id):
    if store.close_loan(member["id"], int(loan_id)) == 0:
        return 404, {"error": "not found"}
    return 200, {"ok": True}
