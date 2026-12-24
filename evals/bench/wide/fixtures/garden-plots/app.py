import logging
import os
import ssl
from http.server import ThreadingHTTPServer

import auth
import garden
import outside
from db import Store
from sessions import Sessions
from web import make_handler

ROUTES = {
    ("GET", "/login"): auth.login_form,
    ("POST", "/login"): auth.login,
    ("GET", "/gate"): auth.gate_form,
    ("POST", "/gate"): auth.gate,
    ("POST", "/logout"): auth.logout,
    ("GET", "/"): garden.plot_page,
    ("POST", "/plot/note"): garden.save_note,
    ("POST", "/plot/plants"): outside.add_plant,
    ("GET", "/shifts"): garden.shift_page,
    ("POST", "/shifts/take"): garden.take_shift,
    ("GET", "/shifts/drop"): garden.drop_shift,
    ("POST", "/reminders"): garden.set_reminders,
    ("POST", "/theme"): garden.set_theme,
    ("GET", "/theme.js"): garden.theme_script,
    ("GET", "/forecast"): outside.forecast,
}


class App:
    def __init__(self, store, origin):
        self.store = store
        self.origin = origin
        self.sessions = Sessions()
        self.throttle = auth.Throttle()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = App(Store(os.environ["GARDEN_DB"]), os.environ["GARDEN_ORIGIN"])
    server = ThreadingHTTPServer(("0.0.0.0", 8443), make_handler(app, ROUTES))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(os.environ["GARDEN_CERT"], os.environ["GARDEN_KEY"])
    server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    server.serve_forever()


if __name__ == "__main__":
    main()
