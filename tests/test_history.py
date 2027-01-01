import json

from playwright.sync_api import expect

from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra
from tests.test_sources import BrowserCase


class History(TurnCase):
    def save_final(self, draft, text):
        url = "/api/messages/" + draft["id"]
        rating = self.client.post(url + "/rating", json={"rating": "down"}).json()
        data = {"text": text, "version": rating["version"], "comment": "Private rating reason"}
        saved = self.client.post(url + "/done", json=data)
        self.assertEqual(saved.status_code, 200)
        return saved.json()

    def test_follow_up_keeps_both_questions_paired_with_their_own_replies(self):
        first = self.generate(terra(answer()))
        saved = self.save_final(first, "We were discussing Growth.")
        self.kb({"label": "kb", "query": "Growth seats"})
        seats = answer("Five seats.", "plan.growth.seats", "5 seats", "product")
        self.responses(terra(seats))
        thread = first["conversation_id"]
        follow = self.draft("How many seats?", conversation_id=thread)
        self.assertEqual(follow.status_code, 200)
        second = follow.json()
        self.assertEqual(second["conversation_id"], thread)
        self.assertNotEqual(first["id"], second["id"])
        for turn, question in [(first, self.marker), (second, "How many seats?")]:
            loaded = self.client.get("/api/messages/" + turn["id"]).json()
            self.assertEqual(loaded["conversation_id"], thread)
            self.assertEqual(loaded["message"], question)
            self.assertEqual(loaded["reply"], turn["reply"])
            self.assertEqual(loaded["final_text"], saved["final_text"] if turn is first else None)

    def test_both_prompts_and_correction_use_edited_context_only(self):
        first = self.generate(terra(answer()))
        thread = first["conversation_id"]
        self.save_final(first, "The plan is Growth.")
        self.generate(terra(answer("Other conversation.")))
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer("Unsupported", "X", "missing")),
                       terra(answer("Five seats.", "plan.growth.seats", "5 seats", "product")))
        response = self.draft("How many seats?", conversation_id=thread)
        self.assertEqual(response.status_code, 200)
        expected = [{"question": self.marker, "final_reply": "The plan is Growth."}]
        calls = self.post.call_args_list[-3:]
        self.assertEqual([c.kwargs["json"]["model"] for c in calls],
                         ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-terra"])
        for call in calls:
            payload = call.kwargs["json"]["input"]
            self.assertEqual(json.loads(payload)["history"], expected)
            self.assertNotIn("Private rating reason", payload)
            self.assertNotIn(first["reply"]["sentences"][0]["text"], payload)

    def test_unknown_thread_stops_before_models_and_rejects_injected_history(self):
        response = self.draft("How many seats?", conversation_id="00000000-0000-0000-0000-000000000001")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.draft("Hi", history=["forged"]).status_code, 422)
        self.post.assert_not_called()

    def test_search_returns_recent_summaries_by_title_or_any_customer_message_only(self):
        title = "Growth plan " + self.marker
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer()))
        first = self.draft(title).json()
        self.save_final(first, "Only in final.")
        self.generate(terra(answer()))
        self.luna({"label": "account"})
        self.post.side_effect = None
        latest = self.draft("Help with 80%_usage", conversation_id=first["conversation_id"]).json()

        def search(query):
            response = self.client.post("/api/conversations/search", json={"query": query})
            self.assertEqual(response.status_code, 200)
            return response.json()

        summary = {"id": first["conversation_id"], "title": title, "message_id": latest["id"], "solved": False}
        recent = search("")
        self.assertEqual(len(recent), 2)
        self.assertEqual(recent[0], summary)
        self.assertEqual(search("  GROWTH  "), [summary])
        self.assertEqual(search("%_usAGE"), [summary])
        for private in ("Only in final", "Private rating reason", "Current price confirmed",
                        "account data", "New Growth subscriptions", "%_mismatch"):
            self.assertEqual(search(private), [])

    def test_reopen_with_unanswered_and_failed_turns_keeps_last_saved_review_private(self):
        first = self.generate(terra(answer()))
        thread = first["conversation_id"]
        saved = self.save_final(first, "Only the edited reply")
        self.luna({"label": "account"})
        self.post.side_effect = None
        private = self.draft("Why did calls fail?", conversation_id=thread).json()
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer("Bad cite.", "X", "missing")),
                       terra(answer("Private failed answer.", None, kind="product")))
        failed = self.draft("Question C", conversation_id=thread).json()
        self.kb({"label": "kb", "query": "Product price"})
        self.responses(terra(answer()))
        last = self.draft("Question D", conversation_id=thread).json()
        result = self.client.get("/api/messages/" + last["id"]).json()
        self.assertEqual(result["title"], self.marker)
        self.assertEqual(result["created_at"], last["created_at"])
        past = result["previous"]
        self.assertEqual([t["id"] for t in past], [first["id"], private["id"], failed["id"]])
        self.assertEqual([t["created_at"] for t in past],
                         [t["created_at"] for t in (first, private, failed)])
        self.assertEqual(past[0]["review"], saved["review"])
        self.assertEqual(past[0]["done_at"], saved["done_at"])
        self.assertEqual(past[0]["reply"], first["reply"])
        self.assertEqual(past[1]["issues"], private["issues"])
        self.assertEqual(past[2]["failure"], failed["failure"])
        for c in self.post.call_args_list[-2:]:
            self.assertEqual(json.loads(c.kwargs["json"]["input"])["history"], [
                {"question": self.marker, "final_reply": "Only the edited reply"},
                {"question": "Why did calls fail?", "final_reply": None},
                {"question": "Question C", "final_reply": None},
            ])


class Conversations(BrowserCase):
    def test_find_by_title_and_message_reopen_then_lock_history(self):
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer()))
        self.page.goto("https://testserver/")
        question = "Growth pricing " + self.marker + " for a new subscription in June?"
        self.page.get_by_label("Customer message").fill(question)
        self.button("Draft").click()
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_be_visible()
        link = self.page.url
        self.button("New conversation").click()
        expect(self.page.get_by_label("Customer message")).to_have_value("")
        search = self.page.get_by_role("searchbox")
        for query in ("growth pric", "in June"):
            search.fill("absent")
            expect(self.page.get_by_text("No matching conversations")).to_be_visible()
            search.fill(query)
            expect(self.button(question[:60])).to_be_visible()
        self.button(question[:60]).click()
        expect(self.page.get_by_text(question, exact=True)).to_be_visible()
        expect(self.button("Copy")).to_be_visible()
        self.assertEqual(self.page.url, link)
        self.button("Log out").click()
        self.page.wait_for_url("**/login")
        expect(search).to_have_count(0)
        self.assertNotIn(self.marker, self.page.locator("body").inner_text())
        self.assertEqual(self.client.get(link).status_code, 303)
        self.assertEqual(self.post.call_count, 2)

    def test_growth_follow_up_and_fresh_thread_have_separate_context(self):
        self.growth()
        self.button("Edit").click()
        edited = "Let's look at Growth."
        self.page.get_by_label("Edit reply").fill(edited)
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_be_visible()
        expect(self.page.get_by_label("Follow-up message")).to_be_in_viewport(ratio=1)
        self.page.reload()
        self.kb({"label": "kb", "query": "Growth seats"})
        self.responses(terra(answer("Growth includes five seats.", "plan.growth.seats",
                                    "5 seats", "product")))
        self.page.get_by_label("Follow-up message").fill("How many seats?")
        self.button("Draft").click()
        expect(self.page.get_by_text("Growth includes five seats.", exact=True)).to_be_visible()
        for call in self.post.call_args_list[-2:]:
            self.assertEqual(json.loads(call.kwargs["json"]["input"])["history"],
                             [{"question": self.marker, "final_reply": edited}])
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_have_count(2)
        self.page.reload()
        expect(self.button("Review details")).to_have_count(1)
        expect(self.page.locator("time[datetime]")).to_have_count(4)
        expect(self.page.get_by_text(edited, exact=True)).to_be_visible()
        self.page.get_by_text("Private explanation", exact=True).click()
        expect(self.page.get_by_text("Current price confirmed.", exact=True)).to_be_visible()
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        self.button("Copy").first.click()
        expect(self.button("Copied")).to_be_visible()
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()"), edited)
        self.button("New conversation").click()
        self.luna({"label": "unclear", "question": "Which plan are you asking about?"})
        self.post.side_effect = None
        self.page.get_by_label("Customer message").fill("How many seats?")
        self.button("Draft").click()
        expect(self.page.get_by_text("Which plan are you asking about?", exact=True)).to_be_visible()
        self.assertEqual(json.loads(self.post.call_args.kwargs["json"]["input"])["history"], [])
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.kb({"label": "kb", "query": "Starter seats"})
        self.responses(terra(answer("Starter includes two seats.", "plan.starter.seats", "2 seats", "product")))
        self.page.get_by_label("Follow-up message").fill("Starter")
        self.button("Draft").click()
        expect(self.page.get_by_text("Starter includes two seats.", exact=True)).to_be_visible()
        for call in self.post.call_args_list[-2:]:
            self.assertEqual(json.loads(call.kwargs["json"]["input"])["history"], [
                {"question": "How many seats?", "final_reply": "Which plan are you asking about?"}])

    def test_delayed_draft_cannot_navigate_away_from_a_reopened_conversation(self):
        self.growth()
        link = self.page.url
        self.button("New conversation").click()
        self.luna({"label": "account"})
        self.post.side_effect = None
        held = []
        self.page.route("**/api/draft", held.append)
        self.page.get_by_label("Customer message").fill("Late investigation")
        with self.page.expect_request("**/api/draft"):
            self.button("Draft").click()
        self.button(self.marker).click()
        expect(self.page.get_by_text("Growth has five seats.").first).to_be_visible()
        with self.page.expect_response("**/api/draft") as response:
            self.serve(held.pop())
        self.assertTrue(response.value.ok)
        response.value.finished()
        self.page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        self.assertEqual(self.page.url, link)
        self.page.reload()
        expect(self.page.get_by_text("Growth has five seats.").first).to_be_visible()

    def test_delayed_save_refreshes_the_current_search_without_replacing_the_open_turn(self):
        self.growth()
        self.button("Thumbs up").click()
        self.button("Done").click()
        original = self.page.url
        self.luna({"label": "account"})
        self.post.side_effect = None
        held = []
        self.page.route("**/api/draft", held.append)
        self.page.get_by_label("Follow-up message").fill("Late investigation")
        with self.page.expect_request("**/api/draft"):
            self.button("Draft").click()
        self.button("New conversation").click()
        self.button(self.marker).click()
        expect(self.button("Copy")).to_be_visible()
        self.page.get_by_role("searchbox").fill("Late investigation")
        expect(self.page.get_by_text("No matching conversations")).to_be_visible()
        self.serve(held.pop())
        expect(self.button(self.marker)).to_be_visible()
        self.assertEqual(self.page.url, original)
        self.button(self.marker).click()
        expect(self.page.locator(".customer-turn p").last).to_have_text("Late investigation")

    def test_last_saved_review_links_stay_on_that_reply_after_a_private_follow_up(self):
        self.growth()
        original = self.page.url
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.luna({"label": "account"})
        self.post.side_effect = None
        self.page.get_by_label("Follow-up message").fill("Investigate my calls")
        self.button("Draft").click()
        expect(self.page.get_by_text("Private note", exact=True)).to_be_visible()
        current = self.page.url
        self.page.reload()
        self.button("Review details").click()
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        expect(self.page.locator("mark")).to_have_text("5 seats")
        citation = self.page.url
        self.button("Close source").click()
        self.assertEqual(self.page.url, current)
        self.assertTrue(citation.startswith(original + "?cite="))
        # Keep the saved review expanded while another private turn arrives.
        self.page.get_by_label("Follow-up message").fill("Check yesterday too")
        self.button("Draft").click()
        expect(self.page.locator(".customer-turn p").last).to_have_text("Check yesterday too")
        latest = self.page.url
        self.assertNotEqual(latest, current)
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        self.button("Close source").click()
        self.assertEqual(self.page.url, latest)
        self.page.reload()
        expect(self.page.locator(".customer-turn p").last).to_have_text("Check yesterday too")
        self.page.goto(citation)
        expect(self.page.locator("mark")).to_have_text("5 seats")
        self.button("Close source").click()
        expect(self.button(self.marker)).to_have_attribute("aria-current", "true")
        self.page.goto(current)
        expect(self.page.get_by_label("Follow-up message")).to_be_visible()

    def test_older_citation_opens_its_source_and_the_complete_conversation(self):
        self.growth()
        first = self.page.url
        self.button("Thumbs up").click()
        self.button("Done").click()
        self.button("Review details").click()
        self.page.get_by_label("Show evidence for C-1", exact=True).click()
        citation = self.page.url
        self.button("Close source").click()
        self.kb({"label": "kb", "query": "Growth price"})
        self.responses(terra(answer()))
        self.page.get_by_label("Follow-up message").fill("Second question")
        self.button("Draft").click()
        self.button("Thumbs up").click()
        self.button("Done").click()
        expect(self.button("Copy")).to_have_count(2)
        newest = self.page.url

        self.page.goto(citation)
        expect(self.page.locator("mark")).to_have_text("5 seats")
        self.button("Close source").click()
        expect(self.button("Copy")).to_have_count(2)
        self.assertEqual(self.page.url, newest)
        self.page.goto(first)
        expect(self.page.locator(".customer-turn p").last).to_have_text("Second question")
        self.luna({"label": "account"})
        self.post.side_effect = None
        self.page.get_by_label("Follow-up message").fill("Third question")
        self.button("Draft").click()
        expect(self.page.locator(".customer-turn p")).to_have_text(
            [self.marker, "Second question", "Third question"])
        history = json.loads(self.post.call_args.kwargs["json"]["input"])["history"]
        self.assertEqual([t["question"] for t in history], [self.marker, "Second question"])
