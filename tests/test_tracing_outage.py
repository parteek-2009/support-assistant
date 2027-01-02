import json
import os
import secrets
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

import httpx
from playwright.sync_api import expect

from server.tracing import export, score, trace_client
from tests.test_draft import answer, terra
from tests.test_routing import DraftCase
from tests.test_sources import BrowserCase


class TracingOutage(BrowserCase):
    def test_score_failure_reports_tracking_gap_while_leaving_copy_available(self):
        self.growth()
        self.trace.create_score.side_effect = TimeoutError("private endpoint")
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_be_visible()
        expect(self.page.get_by_text("Detailed tracking unavailable.", exact=True)).to_be_visible(timeout=1000)
        self.trace.create_score.assert_called_once()

    def test_correction_and_feedback_survive_missing_tracing_without_replay(self):
        self.client.app.state.tracing = None
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer("Hidden mistake.", "X", "invalid")), terra(answer()))
        self.compose()
        expect(self.button("Edit")).to_be_visible()
        warning = self.page.get_by_text("Detailed tracking unavailable.", exact=True)
        expect(warning).to_be_visible(timeout=1200)
        expect(self.page.get_by_text("$0.014055", exact=True)).to_be_visible()
        self.button("Edit").click()
        self.page.get_by_label("Edit reply").fill("Reviewed final wording")
        self.button("Thumbs down").click()
        self.page.get_by_label("Private feedback").fill("Shorter reply")
        self.button("Done").click()
        expect(self.button("Copy")).to_be_visible()
        self.client.app.state.tracing = self.trace
        self.page.reload()
        expect(warning).to_be_visible()
        self.button("Review details").click()
        expect(self.page.get_by_text("Shorter reply", exact=True)).to_be_visible()
        stored = self.client.get("/api/messages/" + self.page.url.split("/")[-1]).json()
        self.assertEqual(stored["final_text"], "Reviewed final wording")
        self.assertEqual(stored["reply"]["sentences"], answer()["sentences"])
        self.assertNotIn("Hidden mistake", str(stored))
        self.assertAlmostEqual(float(stored["timing"]["cost_usd"]), .014055)
        self.assertGreater(stored["timing"]["duration_ms"], 0)
        self.assertEqual(self.post.call_count, 3)
        self.assertFalse(self.trace.mock_calls)
        self.generate(terra(answer()))
        self.trace.start_observation.assert_called_once()
        self.trace.create_score.assert_not_called()


class Delivery(TestCase):
    def test_sdk_transport_failure_is_reported_once_and_recovery_sends_only_new_data(self):
        # Use the installed SDK with a fictional endpoint. No network requests.
        with patch.dict(os.environ, LANGFUSE_PUBLIC_KEY=secrets.token_hex(12),
                        LANGFUSE_SECRET_KEY=secrets.token_hex(12),
                        LANGFUSE_BASE_URL="https://example.invalid"):
            calls = []

            def transport(self, request, **kwargs):
                calls.append(request.content)
                return httpx.Response(503 if len(calls) == 1 else 200, request=request)

            with patch("httpx.Client.send", transport), patch("socket.getaddrinfo", side_effect=OSError()):
                client = trace_client()
                self.assertIsNotNone(client)
                try:
                    first = export(client, {"input": {"message": "Growth"}})
                    self.assertIsNone(first)
                    self.assertEqual(len(calls), 1)
                    second = export(client, {"input": {"message": "Starter"}})
                    self.assertIsNotNone(second)
                    client.flush()
                    self.assertEqual(len(calls), 2)
                    self.assertIn(b"Starter", calls[-1])
                    self.assertNotIn(b"Growth", calls[-1])
                finally:
                    client.shutdown()

    def test_unavailable_score_endpoint_does_not_replay_private_feedback(self):
        calls = []

        def transport(self, request, **kwargs):
            calls.append(request.content)
            return httpx.Response(503, request=request, json={})

        with patch.dict(os.environ, LANGFUSE_PUBLIC_KEY=secrets.token_hex(12),
                        LANGFUSE_SECRET_KEY=secrets.token_hex(12),
                        LANGFUSE_BASE_URL="https://example.invalid"), \
             patch("httpx.Client.send", transport), patch("socket.getaddrinfo", side_effect=OSError()):
            client = trace_client()
            self.assertIsNotNone(client)
            saved = {"final_text": "Growth", "review": {"rating": "up", "version": str(uuid4()),
                     "reason": None, "comments": ["editor@example.org"]}}
            try:
                success = score(client, uuid4().hex, saved)
                client.flush()
                self.assertIs(success, False)
                self.assertEqual(len(calls), 1)
                self.assertNotIn(b"editor@", calls[0])
            finally:
                client.shutdown()


class TransportDelay(DraftCase):
    def test_slow_delivery_cannot_block_the_checked_reply_or_save(self):
        release = threading.Event()

        def stalled(self, request):
            release.wait(5)
            return httpx.Response(503)

        self.kb({"label": "kb", "query": "Growth monthly"})
        self.responses(terra(answer()))
        with patch.dict(os.environ, LANGFUSE_PUBLIC_KEY=secrets.token_hex(12),
                        LANGFUSE_SECRET_KEY=secrets.token_hex(12),
                        LANGFUSE_BASE_URL="https://example.invalid"), \
             patch("httpx.HTTPTransport.handle_request", stalled), ThreadPoolExecutor(1) as pool:
            client = self.client.app.state.tracing = trace_client()
            self.assertIsNotNone(client)
            try:
                response = pool.submit(self.draft, "Growth?", live=True).result(timeout=2)
                result = json.loads(response.text.splitlines()[-1])["result"]
                self.assertIn("reply", result)
                store = self.client.app.state.messages
                store.save.assert_called_once()
                store.visible.return_value = store.save.call_args.args[2]
                release.set()
                wait = self.client.put("/api/messages/" + result["id"] + "/wait", json={"milliseconds": 300})
                self.assertTrue(wait.json()["tracking_missing"])
            finally:
                release.set()
                client.shutdown()
