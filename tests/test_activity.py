from playwright.sync_api import expect

from tests.test_draft import answer, terra
from tests.test_sources import BrowserCase


class Activity(BrowserCase):
    def test_average_uses_measured_waits_and_only_ratings_count_toward_positive_share(self):
        for duration, rating in [(1000, "up"), (2000, "down"), (6000, None)]:
            draft = self.generate(terra(answer()))
            url = "/api/messages/" + draft["id"]
            self.client.put(url + "/wait", json={"milliseconds": duration})
            self.client.put(url + "/wait", json={"milliseconds": 99000})
            if rating:
                self.client.post(url + "/rating", json={"rating": rating})
        self.page.goto("https://testserver/")
        expect(self.page.get_by_role("definition")).to_have_text(["3", "3.0s", "50%"], timeout=1600)

    def test_empty_local_day_after_midnight(self):
        from datetime import datetime, time, timedelta

        self.generate(terra(answer()))
        midnight = datetime.combine(datetime.now().date() + timedelta(days=1), time.min)
        self.page.clock.install(time=midnight - timedelta(seconds=40))
        self.page.goto("https://testserver/")
        values = self.page.get_by_role("definition")
        expect(values).to_have_text(["1", "—", "—"])
        self.page.clock.fast_forward(60000)
        expect(values).to_have_text(["0", "—", "—"], timeout=1600)
