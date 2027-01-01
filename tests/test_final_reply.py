from playwright.sync_api import expect

from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra
from tests.test_sources import BrowserCase


class FinalReply(TurnCase):
    def test_done_validates_the_current_rating_and_commits_only_once(self):
        url = "/api/messages/" + self.generate(terra(answer()))["id"]
        final = {"text": "Growth is available.\n\nHere are the details."}
        self.assertEqual(self.client.post(url + "/done", json=final).status_code, 422)
        version = self.client.post(url + "/rating", json={"rating": "down"}).json()["version"]
        final["version"] = version
        self.assertEqual(self.client.post(url + "/done", json=final).status_code, 422)
        final["comment"] = "Shorter please"
        result = self.client.post(url + "/done", json=final)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["final_text"], final["text"])
        self.assertEqual(self.client.post(url + "/done", json=final).status_code, 409)
        self.assertEqual(self.client.post(url + "/rating", json={"rating": "up"}).status_code, 409)
        self.assertEqual(self.client.post(url + "/comment", json={"text": "late"}).status_code, 409)
        saved = self.client.get(url).json()
        self.assertEqual(saved["review"]["reason"], "Shorter please")
        self.assertEqual(saved["review"]["comments"], [])
        self.assertEqual(saved["reply"]["sentences"], answer()["sentences"])
        self.assertEqual(saved["final_text"], final["text"])


class Clipboard(BrowserCase):
    def test_only_saved_text_reaches_clipboard_after_edit_and_reload(self):
        self.growth()
        self.button("Edit").click()
        final = "Growth includes five seats.\n\nThank you!"
        self.page.get_by_label("Edit reply").fill(final)
        self.button("Thumbs down").click()
        self.page.get_by_label("Private feedback").fill("Make it shorter")
        expect(self.button("Copy")).to_have_count(0)
        self.button("Done").click()
        expect(self.button("Copy")).to_be_visible()
        self.page.reload()
        expect(self.page.get_by_role("button", name="Edit")).to_have_count(0)
        self.button("Review details").click()
        expect(self.page.get_by_text("High", exact=True)).to_be_visible()
        expect(self.page.get_by_text("Growth has five seats.").first).to_be_visible()
        expect(self.page.get_by_text("Make it shorter", exact=True)).to_have_count(1)
        expect(self.page.get_by_text("Thumbs down", exact=True)).to_be_visible()
        self.check_copy(final)

    def check_copy(self, expected):
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        self.button("Copy").click()
        expect(self.button("Copied")).to_be_visible()
        # Paste into a blank field as Meera would. The Windows clipboard uses CRLF.
        self.page.evaluate("document.body.appendChild(document.createElement('textarea')).focus()")
        self.page.keyboard.press("Control+v")
        expect(self.page.locator("body > textarea")).to_have_value(expected)

    def test_clarification_can_be_saved_and_copied_without_a_citation(self):
        question = "What happens when you try to use a sender?"
        self.luna({"label": "unclear", "question": question})
        self.compose()
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.check_copy(question)
        self.assertEqual(self.post.call_count, 1)

    def test_a_failed_save_does_not_unlock_copy_or_discard_the_edit(self):
        self.growth()
        self.button("Edit").click()
        self.page.get_by_label("Edit reply").fill("Still editing")
        self.button("Thumbs up").click()
        self.page.route("**/done", lambda route: route.fulfill(status=503))
        self.button("Done").click()
        expect(self.page.get_by_role("alert")).to_contain_text("Could not save")
        expect(self.button("Copy")).to_have_count(0)
        expect(self.page.get_by_label("Edit reply")).to_have_value("Still editing")
        expect(self.button("Thumbs up")).to_have_attribute("aria-pressed", "true")

    def test_late_done_for_one_message_cannot_replace_another_reply(self):
        self.growth()
        first = self.page.url
        self.button("Thumbs up").click()
        held = []
        self.page.route("**/done", held.append)
        with self.page.expect_request("**/done"):
            self.button("Done").click()
        self.button("Edit message").click()
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer()))
        self.page.get_by_label("Customer message").fill(self.marker + " second question")
        self.button("Draft").click()
        expect(self.button("Thumbs up")).to_be_visible()
        second = self.page.url
        self.assertNotEqual(first, second)

        with self.page.expect_response("**/done") as response:
            self.serve(held.pop())
        self.assertTrue(response.value.ok)
        response.value.finished()
        self.page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        self.assertEqual(self.page.url, second)
        expect(self.button("Copy")).to_have_count(0)
        expect(self.button("Thumbs up")).to_have_attribute("aria-pressed", "false")
        expect(self.page.get_by_text("Growth has five seats.")).to_have_count(0)
        self.page.goto(first)
        expect(self.button("Copy")).to_be_visible()
        expect(self.page.get_by_text("Growth has five seats.")).to_be_visible()
