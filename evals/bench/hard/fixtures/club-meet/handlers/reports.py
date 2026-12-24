def attendance_report(store, request):
    order = request.user.sort_pref or "name"
    rows = store.attendance_counts(request.params["gid"], order)
    return 200, {"rows": rows}
