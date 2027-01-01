"""Fictional turns only. Exercise the real SQL inside an outer rollback."""
import json
from contextlib import contextmanager
from uuid import uuid4

from psycopg.pq import TransactionStatus

from server.messages import Store
from server.search import connect_neon
from tests.check_evidence import project_id
from tests.check_isolation import BRANCH, DATABASE, PROJECT, _neon
from tests.test_draft import answer, terra
from tests.test_routing import DraftCase


def fixture_connection():
    projects = json.loads(_neon("projects", "list", "--output", "json"))
    rows = projects["projects"] if isinstance(projects, dict) else projects
    pid = project_id(rows, PROJECT)
    if not any(p["id"] == pid and p["region_id"] == "aws-ap-southeast-1" for p in rows):
        raise ValueError("Unexpected test project")
    dsn = _neon("connection-string", BRANCH, "--project-id", pid, "--database-name", DATABASE)
    db = connect_neon(dsn)
    db.read_only = False
    return db


@contextmanager
def isolated(db):
    # Verify rollback before any app writes. Each request gets only a savepoint.
    with db.transaction(force_rollback=True):
        db.execute("SET LOCAL application_name = 'vesper-rollback-probe'")
    if db.info.transaction_status != TransactionStatus.IDLE:
        raise RuntimeError("Expected an idle test connection")
    marker = "Vesper fixture " + uuid4().hex
    with db.transaction(force_rollback=True):
        if db.execute("SHOW application_name").fetchone()[0] == "vesper-rollback-probe":
            raise RuntimeError("Rollback failed")

        @contextmanager
        def connect():
            if db.info.transaction_status != TransactionStatus.INTRANS:
                raise RuntimeError("Missing test transaction")
            with db.transaction():
                yield db

        yield connect, marker
    with db.transaction():
        if db.execute("SELECT 1 FROM conversations WHERE title LIKE %s", (marker + "%",)).fetchone():
            raise RuntimeError("Fictional data survived rollback")


class TurnCase(DraftCase):
    @classmethod
    def setUpClass(cls):
        cls.database = fixture_connection()
        cls.addClassCleanup(cls.database.close)

    def setUp(self):
        super().setUp()
        self.connect, self.marker = self.enterContext(isolated(self.database))
        self.client.app.state.messages = Store(self.connect)

    def generate(self, *outputs):
        self.kb({"label": "kb", "query": "Growth monthly price"})
        self.responses(*outputs)
        result = self.draft(self.marker)
        self.assertEqual(result.status_code, 200)
        return result.json()


class Attempts(TurnCase):
    def test_checked_reply_can_be_reopened_before_done_without_a_final_reply(self):
        draft = self.generate(terra(answer()))
        saved = self.client.get("/api/messages/" + draft["id"]).json()
        self.assertEqual(saved["message"], self.marker)
        self.assertEqual(saved["reply"], draft["reply"])
        self.assertIsNone(saved["final_text"])
        self.assertEqual(self.post.call_count, 2)

    def test_retry_keeps_only_the_displayed_draft_and_its_explanation(self):
        bad = terra(answer("First private attempt.", "C-999", "unknown", "product"))
        draft = self.generate(bad, terra(answer()))
        saved = self.client.get("/api/messages/" + draft["id"]).json()
        self.assertEqual(saved["correction"], draft["correction"])
        self.assertNotIn("First private", str(saved))
        self.assertEqual(saved["reply"], draft["reply"])

    def test_second_failure_is_private_even_without_done(self):
        bad = terra(answer("First private attempt.", "C-999", "unknown", "product"))
        draft = self.generate(bad, terra(answer("Second attempt.", None, kind="product")))
        saved = self.client.get("/api/messages/" + draft["id"]).json()
        self.assertEqual(saved["failure"], draft["failure"])
        self.assertNotIn("reply", saved)
        self.assertNotIn("First private", str(saved))
        self.assertIsNone(saved["final_text"])

    def test_private_failure_cannot_be_promoted_by_calling_the_api_directly(self):
        bad = terra(answer("Unknown source.", "C-999", "unknown", "product"))
        url = "/api/messages/" + self.generate(bad, bad)["id"]
        self.assertEqual(self.client.post(url + "/rating", json={"rating": "up"}).status_code, 409)
        override = {"version": str(uuid4()), "text": "Anything"}
        self.assertEqual(self.client.post(url + "/done", json=override).status_code, 409)
        self.assertIsNone(self.client.get(url).json()["final_text"])
