"""Use a real HTTP socket. TestClient and route.fulfill buffer the whole response."""
import json
import socket
import threading
import time

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

from server.draft import Draft, MODEL as WRITER
from server.understand import MODEL as ROUTER, Understanding, request_model
from tests.test_draft import answer, terra
from tests.test_routing import DraftCase
from tests.test_sources import BrowserCase


class Progress(DraftCase):
    def test_model_usage_includes_failed_and_successful_request_time(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))
        luna, terra_response = self.post.side_effect
        for model, schema, response in [(ROUTER, Understanding, luna), (WRITER, Draft, terra_response)]:
            with self.subTest(model=model):
                usage = {}
                responses = iter([None, response])

                def provider(*args, **kwargs):
                    time.sleep(.02)
                    result = next(responses)
                    if result is None:
                        raise httpx.ReadTimeout("interrupted")
                    return result

                self.post.side_effect = provider
                with self.assertRaises(httpx.ReadTimeout):
                    request_model(model, "", {}, schema, (1, 1), usage)
                self.assertIn("duration_ms", usage)
                first = usage["duration_ms"]
                self.assertGreaterEqual(first, 18)
                request_model(model, "", {}, schema, (1, 1), usage)
                self.assertGreaterEqual(usage["duration_ms"] - first, 18)

    def test_wait_breakdown_separates_embedding_connections_database_work_and_save(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))
        def embed(queries):
            time.sleep(.04)
            return iter([[.25] * 384])
        self.client.app.state.embeddings.query_embed.side_effect = embed
        self.client.app.state.messages.save.side_effect = lambda *args: time.sleep(.03)
        response = self.draft("Growth?").json()
        measurements = response["timing"]["breakdown_ms"]
        self.assertGreaterEqual(measurements["save"], 28)
        self.assertEqual(measurements["history"], 0)
        search, = measurements["searches"]
        self.assertGreaterEqual(search["embed"], 38)
        for key in ("bm25_connect", "bm25_query", "cosine_connect", "cosine_query"):
            self.assertGreaterEqual(search[key], 0)
        self.assertNotIn("Growth", str(measurements))

    def test_cards_are_inspectable_before_the_writer_finishes(self):
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer()))
        responses = self.post.side_effect
        release = threading.Event()

        def model(*args, **kwargs):
            if kwargs["json"]["model"] == "gpt-6.1-terra":
                release.wait(15)
            return next(responses)

        self.post.side_effect = model
        self.client.app.state.messages.search.return_value = []
        self.client.app.state.messages.activity.return_value = {
            "drafts": 0, "average_ms": None, "rated": 0, "positive": 0,
        }
        sock = self.enterContext(socket.socket())
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(self.client.app, lifespan="off", access_log=False, log_level="critical")
        server = uvicorn.Server(config)
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(setattr, server, "should_exit", True)
        self.addCleanup(release.set)
        for _ in range(100):
            if server.started:
                break
            time.sleep(.02)
        browser = self.enterContext(sync_playwright()).chromium.launch(channel="chrome")
        self.addCleanup(browser.close)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
        page.context.add_cookies([{"domain": "127.0.0.1", "path": "/", "name": k, "value": v, "secure": True}
                                  for k, v in self.client.cookies.items()])
        page.set_default_timeout(3500)
        page.goto(origin)
        page.get_by_label("Customer message").fill("Growth seats?")
        page.get_by_role("button", name="Draft", exact=True).click()
        expect(page.get_by_text("Card 8", exact=True)).to_be_visible(timeout=3000)
        expect(page.get_by_text("Growth seats?", exact=True)).to_be_visible()
        expect(page.get_by_text("Not cited", exact=True)).to_have_count(0)
        expect(page.get_by_text("Write", exact=True).first).to_be_visible()
        page.get_by_text("Card 8", exact=True).click()
        expect(page.get_by_role("dialog")).to_contain_text("Card 8")
        release.set()

    def test_correction_reports_all_stages_and_costs_without_leaking_failed_text(self):
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer("Hidden bad answer", "X", "missing")), terra(answer()))
        response = self.draft("Growth?", live=True)
        self.assertNotIn("Hidden bad answer", response.text)
        events = [json.loads(line) for line in response.iter_lines()]
        self.assertEqual([e["stage"] for e in events if "stage" in e],
                         ["Understand", "Search", "Write", "Safety checks", "Write", "Safety checks"])
        timing = events[-1]["result"]["timing"]
        self.assertEqual(timing["costs"], {"Understand": .000055, "Search": 0,
                                         "Write": .014, "Safety checks": 0})
        self.assertAlmostEqual(timing["cost_usd"], .014055)
        self.assertGreater(timing["stages"]["Safety checks"], 0)
        self.assertEqual(events[4]["attempt"], 2)
        self.assertNotIn("failed_draft", response.text)


class VisibleTiming(BrowserCase):
    def test_eight_cards_and_total_are_visible_together_on_desktop(self):
        self.growth()
        expect(self.page.get_by_text("Card 8", exact=True)).to_be_in_viewport(ratio=1)
        expect(self.page.get_by_text("Total wait", exact=True)).to_be_in_viewport(ratio=1, timeout=1400)

    def test_click_to_visible_result_includes_browser_delay_and_survives_reopening(self):
        def delay(route):
            time.sleep(.35)
            self.serve(route)

        self.page.route("**/api/draft", delay)
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.growth()
        self.button("Sources").click()
        dialog = self.page.get_by_role("dialog", name="Sources and timing")
        expect(dialog.get_by_text("Total wait")).to_be_visible(timeout=1500)
        expect(dialog).to_contain_text("$0.000055")
        expect(dialog).to_contain_text("$0.007000")
        expect(dialog).to_contain_text("$0.007055")
        measured = dialog.locator("time").last.inner_text()
        self.assertGreaterEqual(float(measured.rstrip("s")), .35)
        self.assertLessEqual(self.page.locator("body").evaluate("el => el.scrollWidth"), 390)
        self.page.reload()
        self.button("Sources").click()
        expect(dialog.get_by_text(measured, exact=True)).to_be_visible()
