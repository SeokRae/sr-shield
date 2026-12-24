import json
import unittest

import auth
from app import create_app
from store import Store
from tests.client import Client


class NotesTest(unittest.TestCase):
    def setUp(self):
        store = Store()
        auth.register(store, "alice", "test-password-a")
        app = create_app(store)
        status, _, content = Client(app).request(
            "POST", "/login", {"name": "alice", "password": "test-password-a"}
        )
        self.assertEqual(status, 200)
        self.anonymous = Client(app)
        self.alice = Client(app, json.loads(content)["token"])

    def test_create_and_read_note(self):
        status, _, content = self.alice.request("POST", "/notes", {"title": "todo", "body": "milk"})
        self.assertEqual(status, 201)
        status, _, content = self.alice.request("GET", f"/notes/{json.loads(content)['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(content)["body"], "milk")

    def test_list_requires_login(self):
        status, _, _ = self.anonymous.request("GET", "/notes")
        self.assertEqual(status, 401)
