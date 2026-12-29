import http.cookiejar
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from app import server
from app.domain import init
from app.accounts import hash_password
from test_workflow import BRIEF

class QuietHandler(server.Handler):
    def log_message(self, *args):
        pass

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.old_db = server.DB
        server.DB = str(Path(cls.temp.name) / "http.sqlite")
        init(server.DB)
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:" + str(cls.http.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()
        server.DB = cls.old_db
        cls.temp.cleanup()

    def setUp(self):
        self.client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.env = patch.dict("os.environ", {"DEMO_PASSWORD": "connected-demo", "DEMO_MARKETING_PASSWORD": "connected-demo", "DEMO_ADVISOR_PASSWORD": "advisor-demo", "PLANNER_USERS_JSON": "", "REQUIRE_NAMED_ACCOUNTS": "0", "GENERATOR": "template"})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def request(self, path, data=None):
        req = urllib.request.Request(self.base + path, data=None if data is None else json.dumps(data).encode(),
                                     headers={} if data is None else {"Content-Type": "application/json"})
        with self.client.open(req) as res:
            return json.load(res)

    def login(self, role):
        return self.request("/api/login", {"role": role, "password": "advisor-demo" if role == "advisor" else "connected-demo"})

    def test_anonymous_and_advisor_are_denied(self):
        for role in (None, "advisor"):
            if role:
                self.login(role)
            for path, data in [("/api/plans", None), ("/api/plans", {"brief": BRIEF}),
                               ("/api/plans/1/launch", {"confirm": True})]:
                with self.assertRaises(urllib.error.HTTPError) as err:
                    self.request(path, data)
                self.assertEqual(err.exception.code, 403)

    def test_full_http_flow_and_reload(self):
        self.login("marketing")
        p = self.request("/api/plans", {"brief": BRIEF})
        base = "/api/plans/" + str(p["id"])
        self.assertEqual(self.request(base)["status"], "planning")
        p = self.request(base + "/approve", {})
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.request(base + "/launch", {"confirm": True})
        self.assertEqual(err.exception.code, 400)
        for a in p["assets"]:
            p = self.request(base + "/assets/" + str(a["id"]) + "/approve", {})
        p = self.request(base + "/launch", {"confirm": True})
        self.assertEqual(p["status"], "launched")
        self.assertEqual(self.request(base)["audit"][0]["action"], "campaign.launched")

    def test_advisor_password_cannot_access_marketing(self):
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.request("/api/login", {"role": "marketing", "password": "advisor-demo"})
        self.assertEqual(err.exception.code, 403)

    def test_named_accounts_assign_roles_and_audit_identity(self):
        import os
        accounts = [
            {"email": "planner@example.edu", "role": "marketing", "password_hash": hash_password("planner-test")},
            {"email": "advisor@example.edu", "role": "advisor", "password_hash": hash_password("advisor-test")},
        ]
        os.environ["PLANNER_USERS_JSON"] = json.dumps(accounts)
        self.assertEqual(self.request("/api/session")["authMode"], "accounts")
        result = self.request("/api/login", {"email": "advisor@example.edu", "password": "advisor-test", "role": "marketing"})
        self.assertEqual(result["role"], "advisor")
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.request("/api/plans")
        self.assertEqual(err.exception.code, 403)
        self.request("/api/login", {"email": "planner@example.edu", "password": "planner-test"})
        plan = self.request("/api/plans", {"brief": BRIEF})
        self.assertEqual(plan["audit"][0]["user"], "planner@example.edu")

    def test_demo_session_cannot_enter_named_mode(self):
        import os
        self.login("marketing")
        os.environ["PLANNER_USERS_JSON"] = json.dumps([
            {"email": "marketing@example.edu", "role": "marketing", "password_hash": hash_password("different-password")}
        ])
        self.assertIsNone(self.request("/api/session")["role"])
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.request("/api/plans")
        self.assertEqual(err.exception.code, 403)

    def test_wrong_password_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.request("/api/login", {"role": "marketing", "password": "wrong"})
        self.assertEqual(err.exception.code, 403)

if __name__ == "__main__":
    unittest.main()
