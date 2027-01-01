from playwright.sync_api import expect

from tests.test_draft import answer, terra
from tests.test_sources import BrowserCase


class Review(BrowserCase):
    def test_edit_and_preview_keep_original_evidence_without_regenerating(self):
        self.growth()
        self.button("Edit").click()
        self.page.get_by_label("Edit reply").fill("Here are your options.")
        expect(self.page.get_by_text("Edited · Check the original sources against your changes.")).to_be_visible()
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        expect(self.page.locator("mark")).to_have_text("5 seats")
        self.button("Close source").click()
        self.button("Preview").click()
        expect(self.page.get_by_text("Here are your options.")).to_be_visible()
        expect(self.page.get_by_text("Original sources", exact=True)).to_be_visible()
        expect(self.page.get_by_text("Cited", exact=True)).to_have_count(1)
        expect(self.button("Copy")).to_have_count(0)
        self.assertEqual(self.post.call_count, 2)
        self.assertEqual([c.kwargs["name"] for c in self.root.start_observation.call_args_list].count("Safety checks"), 1)

    def test_done_needs_a_rating_and_a_new_reason_from_chat_or_the_box(self):
        self.growth()
        done = self.button("Done")
        expect(done).to_be_disabled()
        box = self.page.get_by_label("Private feedback")
        box.fill("Earlier comment")
        self.button("Add private message").click()
        expect(self.page.get_by_text("Feedback saved for this message.")).to_be_visible()
        self.button("Thumbs up").click()
        expect(done).to_be_enabled()
        box.fill("Already typed")
        self.button("Thumbs down").click()
        expect(self.page.get_by_text("What needs changing?")).to_be_visible()
        expect(done).to_be_disabled()
        box.fill("Too long")
        expect(done).to_be_enabled()
        box.press("Enter")
        expect(box).to_have_value("")
        expect(done).to_be_enabled()
        expect(self.page.get_by_text("Too long", exact=True)).to_be_visible()
        self.assertEqual(self.post.call_count, 2)

    def test_storage_failure_does_not_blame_search(self):
        self.page.route("**/api/draft", lambda route: route.fulfill(
            status=503, json={"detail": "Message storage unavailable."}))
        self.compose()
        expect(self.page.get_by_role("alert")).to_contain_text("Could not save")
        expect(self.page.get_by_label("Customer message")).to_have_value(self.marker)
        expect(self.button("Copy")).to_have_count(0)

    def test_retyping_the_same_reason_after_thumbs_down_counts_as_new_input(self):
        self.growth()
        box = self.page.get_by_label("Private feedback")
        box.fill("Too long")
        self.button("Thumbs down").click()
        expect(self.page.get_by_text("What needs changing?")).to_be_visible()
        expect(self.button("Done")).to_be_disabled()
        box.fill("")
        expect(self.button("Done")).to_be_disabled()
        box.fill("Too long")
        expect(self.button("Add private message")).to_be_enabled()
        expect(self.button("Done")).to_be_enabled()
        self.button("Done").click()
        self.button("Review details").click()
        expect(self.page.get_by_text("Too long", exact=True)).to_have_count(1)

    def test_failed_attempt_stays_read_only_with_private_chat_after_reload(self):
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer("First attempt.", "C-999", "unknown", "product")),
                       terra(answer("Final attempt.", None, kind="product")))
        self.compose()
        expect(self.page.get_by_text("Checks failed", exact=True)).to_be_visible()
        box = self.page.get_by_label("Private feedback")
        note = "Missing support for the seat limit."
        box.fill(note)
        self.button("Add private message").click()
        expect(self.page.get_by_text("Feedback saved for this message.")).to_be_visible()
        self.page.reload()
        expect(self.page.get_by_text(note, exact=True)).to_have_count(1)
        expect(self.page.get_by_text("Final attempt.", exact=True)).to_be_visible()
        expect(self.page.get_by_text("First attempt.", exact=True)).to_have_count(0)
        expect(self.page.get_by_text("Not sure", exact=True)).to_be_visible()
        for label in ("Edit", "Done", "Copy", "Thumbs up", "Thumbs down"):
            expect(self.button(label)).to_have_count(0)
        self.assertEqual(self.post.call_count, 3)
