from playwright.sync_api import expect

from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra
from tests.test_sources import BrowserCase


class Resolution(TurnCase):
    def test_only_explicit_authenticated_changes_set_or_clear_solved(self):
        draft = self.generate(terra(answer()))
        thread = draft["conversation_id"]
        self.assertFalse(draft["solved"])
        message = "/api/messages/" + draft["id"]
        status = "/api/conversations/" + thread + "/solved"
        search = "/api/conversations/search"
        self.assertEqual(self.client.put(status, json={"solved": "yes"}).status_code, 422)
        for _ in range(2):
            self.assertEqual(self.client.put(status, json={"solved": True}).json(), {"solved": True})
        self.assertTrue(self.client.get(message).json()["solved"])
        self.assertTrue(self.client.post(search, json={"query": ""}).json()[0]["solved"])
        self.assertFalse(self.generate(terra(answer()))["solved"])
        version = self.client.post(message + "/rating", json={"rating": "up"}).json()["version"]
        self.client.post(message + "/done", json={"version": version, "text": "Saved reply"})
        self.luna({"label": "account"})
        self.post.side_effect = None
        next_turn = self.draft("Thanks, that fixed it.", conversation_id=thread).json()
        self.assertTrue(next_turn["solved"])
        self.assertTrue(self.client.get(message).json()["solved"])
        self.assertEqual(self.client.put(status, json={"solved": False}).json(), {"solved": False})
        self.assertFalse(self.client.get(message).json()["solved"])
        self.client.post("/logout")
        for response in (self.client.get(message), self.client.post(search, json={"query": ""}),
                         self.client.put(status, json={"solved": True})):
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.headers["location"], "/login")


class ManualResolution(BrowserCase):
    def test_solved_is_explicit_and_survives_copy_follow_up_done_and_reload(self):
        self.growth()
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.button("It is solved").click()
        expect(self.button("Solved")).to_have_attribute("aria-pressed", "true")
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        self.button("Copy").click()
        expect(self.button("Copied")).to_be_visible()
        self.page.reload()
        expect(self.button("Solved")).to_be_visible()
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer("Five seats.", "plan.growth.seats", "5 seats", "product")))
        self.page.get_by_label("Follow-up message").fill("Thanks, that worked. How many seats?")
        self.button("Draft").click()
        expect(self.button("Thumbs up")).to_be_visible()
        expect(self.button("Solved")).to_be_visible()
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_have_count(2)
        self.page.set_viewport_size({"width": 390, "height": 840})
        self.page.reload()
        expect(self.button("Solved")).to_be_visible()
        self.button("Open sidebar").click()
        expect(self.page.locator('[aria-current=true] [aria-label=Solved]')).to_be_visible()
        self.button("Collapse sidebar").click()
        self.button("Solved").click()
        expect(self.button("It is solved")).to_be_visible()
        self.page.reload()
        expect(self.button("It is solved")).to_be_visible()
        self.assertLessEqual(self.page.locator("body").evaluate("el => el.scrollWidth"), 390)
        self.assertEqual(self.post.call_count, 4)
