import json
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx
from fastapi import HTTPException
from playwright.sync_api import expect

from tests.test_draft import answer, terra
from tests.test_routing import DraftCase
from tests.test_sources import BrowserCase


class Resume(DraftCase):
    def test_retry_cannot_replace_the_input_or_restart_after_losing_the_checkpoint(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.post.side_effect = [self.post.return_value, httpx.ReadTimeout("unavailable")]
        key = str(uuid4())
        self.draft("Growth?", live=True, request_id=key)
        self.assertEqual(self.draft("Another question", live=True, request_id=key).status_code, 409)
        self.client.app.state.messages.read.side_effect = HTTPException(404, "Not saved")
        lost = self.draft("Growth?", live=True, request_id=str(uuid4()), resume=True)
        self.assertEqual(lost.status_code, 409)
        self.assertEqual(self.post.call_count, 2)

    def test_reported_usage_counts_even_if_a_service_response_is_unusable(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer(text="  ")), terra(answer()))
        luna, invalid, valid = self.post.side_effect
        self.luna({"label": "kb", "query": ""})
        self.post.side_effect = [self.post.return_value, luna, invalid, valid]
        key = str(uuid4())

        def retry():
            reply = self.draft("Growth?", live=True, request_id=key)
            return json.loads(reply.text.splitlines()[-1])
        self.assertEqual(retry()["failed"], "Understand")
        self.assertEqual(retry()["failed"], "Write")
        timing = retry()["result"]["timing"]
        self.assertAlmostEqual(timing["cost_usd"], .01411)
        self.assertAlmostEqual(timing["costs"]["Understand"], .00011)
        self.assertAlmostEqual(timing["costs"]["Write"], .014)

    def test_failed_correction_reuses_search_and_keeps_the_single_correction_limit(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer("First failure", "X", "invalid")),
                       terra(answer("Second failure", "X", "invalid")))
        luna, first, second = self.post.side_effect
        self.post.side_effect = [luna, first, httpx.ReadTimeout("private details"), second]
        key = str(uuid4())
        response = self.draft("Growth?", live=True, request_id=key)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("First failure", response.text)
        self.assertNotIn("private details", response.text)
        self.assertEqual(json.loads(response.text.splitlines()[-1])["failed"], "Write")
        retry = self.draft("Growth?", live=True, request_id=key)
        events = [json.loads(line) for line in retry.iter_lines()]
        self.assertEqual(events[0]["attempt"], 2)
        self.assertEqual(events[-1]["result"]["failure"]["text"], "Second failure")
        self.assertAlmostEqual(events[-1]["result"]["timing"]["cost_usd"], .014055)
        self.assertEqual(self.db.call_count, 2)
        self.assertEqual(self.post.call_count, 4)
        self.assertEqual([call.kwargs["name"] for call in self.root.start_observation.call_args_list],
                         ["Understand", "Search", "Write", "Safety checks", "Write", "Safety checks"])


class Outages(BrowserCase):
    def test_unknown_progress_names_cannot_select_a_retry_action(self):
        requests = []
        events = iter([
            [{"stage": "Wrtie"}, {"failed": "Search"}],
            [{"stage": "Write"}, {"failed": "Wrtie"}],
            [{"stage": "Write"}, {"failed": "Write", "detail": "Unable to write the reply."}],
        ])

        def stream(route):
            requests.append(route.request.post_data_json["request_id"])
            body = "".join(json.dumps(event) + "\n" for event in next(events))
            route.fulfill(content_type="application/x-ndjson", body=body)

        self.page.route("**/api/draft", stream)
        self.compose()
        for _ in range(2):
            expect(self.page.get_by_role("alert")).to_contain_text("unknown progress step", timeout=1600)
            expect(self.button("Retry search")).to_have_count(0)
            with self.page.expect_response("**/api/draft"):
                self.button("Retry").click()
        expect(self.button("Retry writing")).to_be_visible()
        self.assertEqual(len(set(requests)), 1)
        self.post.assert_not_called()

    def test_retry_understanding_keeps_question_and_blocks_search(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))
        self.post.side_effect = [httpx.ReadTimeout("sensitive"), *self.post.side_effect]
        self.compose()
        expect(self.button("Retry")).to_be_visible(timeout=1500)
        expect(self.page.get_by_text(self.marker, exact=True)).to_be_visible()
        self.db.assert_not_called()
        self.button("Retry").click()
        expect(self.button("Edit")).to_be_visible()
        self.assertEqual(self.post.call_count, 3)

    def test_search_requires_both_branches_and_retry_writing_keeps_cards_on_mobile(self):
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer()))
        luna, writer = self.post.side_effect
        self.post.side_effect = [luna, httpx.ReadTimeout("private"), writer]
        self.db.side_effect = TimeoutError("private")
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.compose()
        retry = self.button("Retry search")
        expect(retry).to_be_visible(timeout=1700)
        self.db.side_effect = None
        embed = self.client.app.state.embeddings.query_embed
        embed.side_effect = RuntimeError("private")
        with self.page.expect_response("**/api/draft"):
            retry.click()
        expect(retry).to_be_visible()
        expect(self.page.get_by_role("alert")).to_contain_text("Full search")
        self.assertEqual(self.post.call_count, 1)
        embed.side_effect = lambda queries: iter([[.25] * 384])
        retry.click()
        expect(self.button("Retry writing")).to_be_visible()
        before = self.db.call_count
        self.button("Sources").click()
        expect(self.page.get_by_text("Card 8", exact=True)).to_be_visible()
        expect(self.page.get_by_text("Generation details")).to_be_visible()
        self.page.keyboard.press("Escape")
        self.button("Retry writing").click()
        expect(self.button("Edit")).to_be_visible()
        self.assertEqual(self.post.call_count, 3)
        self.assertEqual(before, self.db.call_count)
        stages = [c.kwargs for c in self.root.start_observation.call_args_list]
        self.assertEqual([s["name"] for s in stages], ["Understand", "Search", "Write", "Safety checks"])
        self.assertEqual(list(stages[-1]["output"].values()), ["pass"] * 5)


class Startup(DraftCase):
    def test_failed_startup_load_blocks_only_search_and_manual_retry_loads_again(self):
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer()))
        embedding = Mock()
        embedding.embed.return_value = iter([[.2] * 384])
        embedding.query_embed.return_value = iter([[.2] * 384])
        key = str(uuid4())
        with patch("fastembed.TextEmbedding", side_effect=[RuntimeError(), embedding]), self.client:
            self.client.app.state.messages = Mock()
            self.client.app.state.tracing = None
            result = self.draft("Growth?", live=True, request_id=key)
            self.assertEqual(json.loads(result.text.splitlines()[-1])["failed"], "Search")
            result = self.draft("Growth?", live=True, request_id=key)
            self.assertIn("reply", json.loads(result.text.splitlines()[-1])["result"])
            self.assertEqual(self.post.call_count, 2)
