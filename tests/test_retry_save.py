import json
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from fastapi import HTTPException
from playwright.sync_api import Error, expect

from tests.test_draft import answer, terra
from tests.test_routing import DraftCase
from tests.test_sources import BrowserCase


class Recovery(BrowserCase):
    def test_private_feedback_can_be_retried_on_the_original_failed_turn_after_a_follow_up(self):
        self.kb({"label": "kb", "query": "Growth seats"})
        bad = terra(answer("Bad citation.", "X", "invalid"))
        self.responses(bad, bad)
        self.compose()
        expect(self.page.get_by_text("Checks failed", exact=True)).to_be_visible()
        original = urlsplit(self.page.url).path.split("/")[-1]
        note = "Please check the seat limit"
        self.page.route("**/comment", lambda route: route.fulfill(status=503), times=1)
        self.page.get_by_label("Private feedback").fill(note)
        self.button("Add private message").click()
        expect(self.button("Retry save")).to_be_visible()
        self.kb({"label": "kb", "query": "Growth monthly"})
        self.responses(terra(answer()))
        self.page.get_by_label("Follow-up message").fill("What is the price?")
        self.button("Draft").click()
        expect(self.button("Edit")).to_be_visible()
        latest = urlsplit(self.page.url).path.split("/")[-1]
        self.button("New conversation").click()
        expect(self.button("Retry save")).to_have_count(0)
        self.button(self.marker).click()
        past = self.page.locator(".past")
        expect(past.get_by_label("Private feedback")).to_have_value(note, timeout=2200)
        past.get_by_role("button", name="Retry save").click()
        expect(past.get_by_text("Feedback saved for this message.")).to_be_visible()
        self.assertEqual(self.client.get("/api/messages/" + original).json()["review"]["comments"], [note])
        self.assertEqual(self.client.get("/api/messages/" + latest).json()["review"]["comments"], [])
        self.assertEqual(self.post.call_count, 5)
        for call in self.post.call_args_list:
            self.assertNotIn(note, call.kwargs["json"]["input"])

    def test_edit_message_cannot_mix_with_a_paused_new_conversation(self):
        self.growth()
        self.button("New conversation").click()
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer()))
        luna, writer = self.post.side_effect
        self.post.side_effect = [luna, httpx.ReadTimeout("interrupted"), writer]
        question = "How much is Growth?"
        box = self.page.get_by_label("Customer message")
        box.fill(question)
        self.button("Draft").click()
        expect(self.button("Retry writing")).to_be_visible()
        self.button(self.marker).click()
        self.button("Edit message").click()
        expect(box).to_have_value(self.marker, timeout=1500)
        expect(self.button("Retry writing")).to_have_count(0)
        expect(self.page.get_by_text("Card 8", exact=True)).to_have_count(0)
        box.fill("A separate edit")
        self.button("Home").click()
        expect(self.page.get_by_text(question, exact=True)).to_be_visible()
        expect(self.page.get_by_text("Card 8", exact=True)).to_be_visible()
        self.button("Retry writing").click()
        expect(self.button("Edit")).to_be_visible()
        self.assertEqual(self.post.call_count, 5)
        self.assertEqual(json.loads(self.post.call_args.kwargs["json"]["input"])["message"], question)
        self.button(self.marker).click()
        self.button("Edit message").click()
        expect(box).to_have_value("A separate edit")

    def test_host_outage_while_reopening_cannot_turn_a_follow_up_into_a_new_question(self):
        self.growth()
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.page.get_by_label("Follow-up message").fill("Keep this follow-up")
        self.button("New conversation").click()
        self.page.route("**/api/messages/*", lambda route: route.abort(), times=1)
        self.button(self.marker).click()
        expect(self.button("Retry")).to_be_visible(timeout=1500)
        expect(self.button("Draft")).to_have_count(0)
        self.button("Retry").click()
        expect(self.page.get_by_label("Follow-up message")).to_have_value("Keep this follow-up")
        self.assertEqual(self.post.call_count, 2)

    def test_review_survives_switch_without_leaking_into_another_conversation(self):
        self.growth()
        self.button("Edit").click()
        self.page.get_by_label("Edit reply").fill("Edited reply")
        self.button("Thumbs down").click()
        self.page.get_by_label("Private feedback").fill("Private reason")
        self.button("New conversation").click()
        self.page.get_by_label("Customer message").fill("Another question")
        self.assertNotIn("Private reason", self.page.locator("body").inner_text())
        self.button(self.marker).click()
        expect(self.page.get_by_label("Edit reply")).to_have_value("Edited reply", timeout=1800)
        expect(self.page.get_by_label("Private feedback")).to_have_value("Private reason")
        expect(self.button("Done")).to_be_enabled()
        self.assertFalse(self.page.evaluate("dispatchEvent(new Event('beforeunload', { cancelable: true }))"))
        self.button("New conversation").click()
        expect(self.page.get_by_label("Customer message")).to_have_value("Another question")
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)

    def lose_response(self, route):
        req = route.request
        result = self.client.post(urlsplit(req.url).path, content=req.post_data_buffer,
                                  headers={"content-type": "application/json"})
        self.assertTrue(result.is_success)
        route.abort()

    def test_failed_done_then_lost_confirmation_keeps_one_reply_and_one_score(self):
        self.growth()
        self.button("Edit").click()
        self.page.get_by_label("Edit reply").fill("Edited for Growth")
        self.button("Thumbs down").click()
        self.page.get_by_label("Private feedback").fill("Shorten it")
        self.page.route("**/done", self.lose_response, times=1)
        self.page.route("**/done", lambda route: route.fulfill(status=503), times=1)
        self.button("Done").click()
        retry = self.button("Retry save")
        expect(retry).to_be_visible(timeout=1500)
        expect(self.page.get_by_role("alert")).to_contain_text("Refreshing or closing")
        expect(self.page.get_by_label("Edit reply")).to_have_value("Edited for Growth")
        expect(self.page.get_by_label("Private feedback")).to_have_value("Shorten it")
        expect(self.button("Copy")).to_have_count(0)
        with self.page.expect_event("requestfailed"):
            retry.click()
        expect(retry).to_be_enabled()
        expect(self.button("Copy")).to_have_count(0)
        retry.click()
        expect(self.button("Copy")).to_be_visible()
        self.page.reload()
        self.button("Review details").click()
        expect(self.page.get_by_text("Edited for Growth", exact=True)).to_have_count(1)
        expect(self.page.get_by_text("Shorten it", exact=True)).to_have_count(1)
        self.assertEqual(self.post.call_count, 2)
        self.trace.create_score.assert_called_once()

    def test_dropped_comment_confirmation_does_not_turn_a_reason_into_an_extra_comment(self):
        self.growth()
        self.button("Thumbs down").click()
        self.page.route("**/comment", self.lose_response, times=1)
        self.page.get_by_label("Private feedback").fill("Missing condition")
        self.button("Add private message").click()
        self.button("Retry save").click()
        expect(self.button("Done")).to_be_enabled()
        self.page.reload()
        expect(self.page.get_by_text("Missing condition", exact=True)).to_have_count(1, timeout=1500)
        self.assertEqual(self.post.call_count, 2)

    def test_checked_draft_survives_storage_outage_then_lost_host_response(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))

        def no_storage(route):
            store = self.client.app.state.messages
            def down():
                raise HTTPException(503, "Message storage unavailable.")
            store.connection = down
            try:
                self.serve(route)
            finally:
                store.connection = self.connect

        self.page.route("**/api/draft", self.lose_response, times=1)
        self.page.route("**/api/draft", no_storage, times=1)
        self.compose()
        expect(self.button("Retry save")).to_be_visible(timeout=2000)
        expect(self.page.get_by_text(self.marker, exact=True)).to_be_visible()
        expect(self.page.get_by_text("Card 8", exact=True)).to_be_visible()
        self.button("Retry save").click()
        expect(self.button("Retry")).to_be_visible()
        expect(self.button("Copy")).to_have_count(0)
        self.button("Retry").click()
        expect(self.button("Edit")).to_be_visible()
        expect(self.button(self.marker)).to_have_count(1)
        self.assertEqual(self.post.call_count, 2)
        self.trace.start_observation.assert_called_once()

    def test_returning_to_a_paused_follow_up_keeps_the_retrieved_cards(self):
        self.growth()
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.kb({"label": "kb", "query": "Growth monthly"})
        self.responses(terra(answer()))
        luna, write = self.post.side_effect
        self.post.side_effect = [luna, httpx.ReadTimeout("private"), write]
        self.page.get_by_label("Follow-up message").fill("Monthly?")
        self.button("Draft").click()
        expect(self.button("Retry writing")).to_be_visible()
        self.button("New conversation").click()
        self.assertEqual(self.page.get_by_label("Customer message").input_value(), "")
        self.button(self.marker).click()
        expect(self.button("Retry writing")).to_be_visible(timeout=2000)
        expect(self.page.get_by_text("Card 8", exact=True)).to_be_visible()
        self.button("Retry writing").click()
        expect(self.button("Edit")).to_be_visible()
        self.assertEqual(self.post.call_count, 5)

    def test_host_interruption_before_connection_and_during_a_draft(self):
        self.page.route("https://testserver/", lambda route: route.abort("connectionrefused"), times=1)
        with self.assertRaisesRegex(Error, "CONNECTION_REFUSED"):
            self.page.goto("https://testserver/")
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))
        self.page.route("**/api/draft", lambda route: route.fulfill(status=503), times=1)
        self.compose()
        expect(self.button("Retry")).to_be_visible()
        expect(self.page.get_by_text(self.marker, exact=True)).to_be_visible()
        self.post.assert_not_called()
        self.button("Retry").click()
        expect(self.button("Edit")).to_be_visible()
        self.assertEqual(self.post.call_count, 2)


class UncertainCommit(DraftCase):
    def test_failed_confirmation_is_checked_again_before_any_new_write(self):
        self.luna({"label": "account"})
        uid = str(uuid4())
        store = self.client.app.state.messages
        failure = HTTPException(503, "Message storage unavailable.")
        store.save.side_effect = [failure, AssertionError("Repeated a committed save")]
        store.read.side_effect = [failure, {"id": uid, "message": "Investigate"}]

        def attempt():
            response = self.draft("Investigate", live=True, request_id=uid)
            return json.loads(response.text.splitlines()[-1])

        self.assertEqual(attempt()["failed"], "Save")
        self.assertEqual(attempt()["failed"], "Save")
        self.assertEqual(attempt()["result"]["id"], uid)
        self.assertEqual(self.post.call_count, 1)
        store.save.assert_called_once()
