import os
import secrets
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from fastapi.testclient import TestClient
from server.app import app


class WebTest(unittest.TestCase):
    def setUp(self):
        dist = Path(self.enterContext(TemporaryDirectory()))
        (dist / "index.html").write_text("<div id=root></div>")
        self.enterContext(patch("server.app.DIST", dist))


class Access(WebTest):
    def setUp(self):
        super().setUp()
        self.code = secrets.token_urlsafe()
        self.enterContext(patch.dict(os.environ, VESPER_PASSCODE=self.code))
        self.client = TestClient(app, base_url="https://testserver", follow_redirects=False)

    def test_locked_links(self):
        for path in ("/", "/sources/example", "/docs", "/openapi.json"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 303)
                self.assertEqual(response.headers["location"], "/login")

    def test_wrong_passcode(self):
        response = self.client.post("/login", json={"passcode": "incorrect"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Wrong passcode")
        self.assertFalse(self.client.cookies)

    def test_session_and_logout(self):
        response = self.client.post("/login", json={"passcode": self.code})
        self.assertEqual(response.status_code, 204)
        cookie = response.headers["set-cookie"].lower()
        for flag in ("secure", "httponly", "samesite=strict"):
            self.assertTrue(flag in cookie)
        previous = dict(self.client.cookies)
        self.assertTrue(previous)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.post("/logout").status_code, 204)
        self.client.cookies.update(previous)
        self.assertEqual(self.client.get("/sources/example").status_code, 303)

    def test_logout_after_session_expiry(self):
        response = self.client.post("/login", json={"passcode": self.code})
        self.assertEqual(response.status_code, 204)
        self.assertTrue(self.client.cookies)
        with patch("server.auth.monotonic", return_value=monotonic() + 8 * 3600):
            self.assertEqual(self.client.get("/").status_code, 303)
            self.assertEqual(self.client.post("/logout").status_code, 204)
            self.assertFalse(self.client.cookies)
            self.assertEqual(self.client.get("/sources/example").status_code, 303)

    def test_invalid_payload_never_echoes_input(self):
        response = self.client.post("/login", json={"passcode": [self.code]})
        self.assertEqual(response.status_code, 422)
        self.assertTrue(self.code not in response.text)

    def test_unconfigured_server_stays_locked(self):
        del os.environ["VESPER_PASSCODE"]
        response = self.client.post("/login", json={"passcode": self.code})
        self.assertEqual(response.status_code, 401)
        self.assertFalse(self.client.cookies)


class Startup(WebTest):
    def test_one_load_for_two_visits(self):
        with self.assertLogs("vesper", level="INFO") as logs:
            with TestClient(app) as client:
                for _ in range(2):
                    self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(len(logs.output), 2)
        self.assertRegex(logs.output[0], r"before.*BAAI/bge-small-en-v1.5.*[0-9.]+ MiB")
        self.assertRegex(logs.output[1], r"after.*384 dimensions.*[0-9.]+ MiB")


class LoginLimits(unittest.TestCase):
    def test_repeated_failures_slow_down(self):
        client = TestClient(app, base_url="https://testserver")
        clock = self.enterContext(patch("server.auth.monotonic", return_value=monotonic() + 61))
        with patch.dict(os.environ, VESPER_PASSCODE=secrets.token_urlsafe()):
            for _ in range(10):
                response = client.post("/login", json={"passcode": "incorrect"})
            self.assertEqual(response.status_code, 429)
            clock.return_value += 61
            response = client.post("/login", json={"passcode": os.environ["VESPER_PASSCODE"]})
            self.assertEqual(response.status_code, 204)
            client.post("/logout")
