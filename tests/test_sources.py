"""Run the built app in Chrome against authenticated FastAPI requests."""
from unittest.mock import Mock
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra


class BrowserCase(TurnCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        playwright = cls.enterClassContext(sync_playwright())
        cls.browser = playwright.chromium.launch(channel="chrome")
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        super().setUp()
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 960})
        self.page.set_default_timeout(4500)
        self.addCleanup(self.page.close)
        self.page.route("**/*", self.serve)

    def serve(self, route):
        request = route.request
        url = urlsplit(request.url)
        if url.netloc != "testserver":
            return route.abort()
        response = self.client.request(request.method, url.path, content=request.post_data_buffer,
                                       headers={"content-type": request.headers.get("content-type", "")})
        headers = {k: v for k, v in response.headers.items() if k in ("content-type", "location")}
        route.fulfill(status=response.status_code, headers=headers, body=response.content)

    def button(self, name):
        return self.page.get_by_role("button", name=name, exact=True)

    def compose(self):
        self.page.goto("https://testserver/")
        self.page.get_by_label("Customer message").fill(self.marker)
        self.button("Draft").click()

    def growth(self, *, seat_text="Growth has 5 seats per workspace."):
        self.kb({"label": "kb", "query": "Growth seats and price"})
        cards = [f"What Growth includes\n\n{seat_text}", *(f"Card {n}" for n in range(2, 9))]
        rows = [(f"C-{rank}", "private-source", text, rank) for rank, text in enumerate(cards, 1)]
        cursor = Mock()
        cursor.fetchall.return_value = rows
        self.db.return_value.execute = Mock(return_value=cursor)
        price = answer(kind="product")
        seats = answer("Growth has five seats.", "C-1", "5 seats", "product")
        price["sentences"] += seats["sentences"]
        self.responses(terra(price))
        self.compose()
        expect(self.page.get_by_text("Growth has five seats.").first).to_be_visible()


class Sources(BrowserCase):
    def test_highlights_every_exact_occurrence_in_context(self):
        body = "Growth has 5 seats. Beyond 5 seats, extra seats cost more."
        self.growth(seat_text=body)
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        dialog = self.page.get_by_role("dialog")
        expect(dialog).to_contain_text(body)
        expect(dialog.locator("mark")).to_have_text(["5 seats", "5 seats"])

    def test_citation_highlights_only_the_checked_words_inside_the_card(self):
        self.growth()
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        dialog = self.page.get_by_role("dialog")
        expect(dialog).to_contain_text("Growth has 5 seats per workspace.")
        expect(dialog.locator("mark")).to_have_text("5 seats")

    def test_confirmed_fact_link_reopens_in_context_and_locks_after_logout(self):
        self.growth()
        self.page.get_by_label("Show evidence for plan.growth.price").click()
        dialog = self.page.get_by_role("dialog")
        expect(dialog).to_contain_text("Confirmed fact")
        expect(dialog.locator("mark")).to_have_text("$129 per month")
        expect(dialog).to_contain_text("2026-09-01")
        url = self.page.url
        self.page.reload()
        expect(dialog.locator("mark")).to_have_text("$129 per month")
        self.button("Close source").click()
        self.button("Log out").click()
        self.page.wait_for_url("**/login")
        # Playwright routes only the first hop of a redirect. Check both protected
        # URLs directly, then visit the location FastAPI returned.
        for path in (url, url.replace("/replies/", "/api/messages/")):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.headers["location"], "/login")
        self.page.goto("https://testserver" + response.headers["location"])
        expect(self.page.get_by_label("Passcode", exact=True)).to_be_visible()
        self.assertNotIn("Growth", self.page.locator("body").inner_text())

    def test_narrow_sources_includes_original_labels_uncited_card_and_timing(self):
        self.growth()
        self.page.set_viewport_size({"width": 1100, "height": 840})
        self.button("Sources").click()
        panel = self.page.get_by_role("dialog", name="Sources and timing")
        expect(panel).to_be_visible()
        for width in (1100, 390):
            self.page.set_viewport_size({"width": width, "height": 840})
            expect(self.page.get_by_text("Cited", exact=True)).to_have_count(1)
            expect(self.page.get_by_text("Not cited", exact=True)).to_have_count(7)
            expect(self.page.get_by_text("Generation details")).to_be_visible()
            self.assertLessEqual(self.page.locator("body").evaluate("el => el.scrollWidth"), width)
        self.page.get_by_text("Card 8", exact=True).click()
        expect(self.page.get_by_role("dialog", name="Retrieved card · C-8")).to_contain_text("Card 8")
        expect(self.page.locator("mark")).to_have_count(0)
        self.button("Close source").click()
        expect(panel).to_be_visible()
        self.page.keyboard.press("Escape")
        expect(panel).not_to_be_visible()
