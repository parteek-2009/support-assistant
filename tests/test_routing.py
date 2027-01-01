import json
import os
import secrets
import unittest
from unittest.mock import Mock, patch

import httpx
from fastapi.testclient import TestClient

from server.app import app


class DraftCase(unittest.TestCase):
    def setUp(self):
        code = secrets.token_urlsafe()
        self.enterContext(patch.dict(os.environ, VESPER_PASSCODE=code,
                                    OPENAI_API_KEY=secrets.token_urlsafe(),
                                    DATABASE_URL="postgresql://localhost/fixture"))
        self.post = self.enterContext(patch("httpx.post"))
        self.db = self.enterContext(patch("psycopg.connect"))
        self.trace = Mock()
        self.root = self.trace.start_observation.return_value
        self.root.trace_id = "fixture"
        self.enterContext(patch.object(app, "state", Mock(tracing=self.trace)))
        self.client = TestClient(app, base_url="https://testserver", follow_redirects=False)
        self.assertEqual(self.client.post("/login", json={"passcode": code}).status_code, 204)
        self.addCleanup(self.client.close)
        self.addCleanup(self.client.post, "/logout")

    def draft(self, message, **extra):
        return self.client.post("/api/draft", json={"message": message, **extra})

    def kb(self, *issues):
        self.luna(*issues)
        app.state.embeddings.query_embed.side_effect = lambda queries: iter([[0.25] * 384])
        db = self.db.return_value.__enter__.return_value = self.db.return_value
        rows = [(f"C-{n}", "private-source", f"Card {n}", n) for n in range(1, 10)]
        db.execute.return_value.fetchall.return_value = rows

    def responses(self, *outputs):
        self.post.side_effect = [self.post.return_value, *[
            httpx.Response(200, request=httpx.Request("POST", "https://example.org"),
                json={"status": "completed", "usage": {"input_tokens": 5000, "output_tokens": 400},
                      "output": [{"type": "message", "content": [
                          {"type": "output_text", "text": json.dumps(output)}]}]})
            for output in outputs]]

    def luna(self, *issues):
        rows = [dict({"query": "", "question": "", "refund": False}, **item)
                for item in issues]
        self.post.return_value = httpx.Response(200, request=httpx.Request("POST", "https://example.org"),
            json={"status": "completed", "usage": {"input_tokens": 300, "output_tokens": 50},
                  "output": [{"type": "message", "content": [
                      {"type": "output_text", "text": json.dumps({"issues": rows})}]}]})


class Routing(DraftCase):
    def test_protected_route_rejects_blank_input_without_contacting_providers(self):
        self.assertEqual(self.draft("  ").status_code, 422)
        self.assertEqual(self.draft("Hi", history=["untrusted"]).status_code, 422)
        self.client.post("/logout")
        self.assertEqual(self.draft("How much?").status_code, 303)
        self.post.assert_not_called()
        self.db.assert_not_called()

    def test_unclear_request_yields_question_and_private_reason_only(self):
        question = "What happens when you try to use a sender?"
        missing = "The exact sender behaviour is unclear."
        self.luna({"label": "unclear", "question": question})
        result = self.draft("My senders aren’t working.")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["issues"], [
            {"label": "unclear", "question": question, "private_reason": missing}])
        self.db.assert_not_called()
        self.assertEqual(self.post.call_count, 1)
        payload = self.post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "gpt-6-luna")
        self.assertFalse(payload["store"])
        self.assertEqual(json.loads(payload["input"]),
                         {"message": "My senders aren’t working.", "history": []})

    def test_luna_cannot_insert_a_diagnosis_into_the_private_note(self):
        question = "What happens when you try to send a message?"
        self.luna({"label": "unclear", "question": question,
                   "missing": "Probably a suspension. Contact Ops."})
        result = self.draft("Sending doesn't work")
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("suspension", result.text)
        self.db.assert_not_called()

    def test_safe_questions_and_handoffs_are_readable_on_the_trace(self):
        self.luna({"label": "unclear",
                   "question": "What were you trying to do, and what happened instead?"},
                  {"label": "ops", "refund": True})
        result = self.draft("Something broke. Can we get a refund?")
        self.assertEqual(result.status_code, 200)
        visible = result.json()["issues"]
        self.assertIn("intended action", visible[0]["private_reason"])
        self.assertEqual(self.trace.start_observation.call_args.kwargs["output"]["issues"], visible)
        self.db.assert_not_called()

    def test_handoffs_never_expose_model_advice_queries_or_replies(self):
        for message, label, reason in (
            ("Investigate my stalled campaign", "account", "account"),
            ("Confirmed app bug", "bug", "defect"),
            ("Refund my last payment", "ops", "Tara"),
            ("Extend my trial", "ops", "decision"),
        ):
            with self.subTest(label=label):
                refund = "Refund" in message
                self.luna({"label": label, "query": "unwanted search", "refund": refund,
                           "question": "Probably a timezone issue. Try again"})
                result = self.draft(message)
                self.assertEqual(result.status_code, 200)
                issue, = result.json()["issues"]
                self.assertEqual(issue["label"], label)
                self.assertIn(reason, issue["private_reason"])
                if refund:
                    self.assertEqual(issue["confidence"], "Not sure")
                self.assertFalse(set(issue) - {"label", "private_reason", "confidence"})
                self.assertNotIn("Try again", result.text)
                self.assertNotIn("timezone", result.text)
                self.db.assert_not_called()
        self.assertEqual(self.post.call_count, 4)

    def test_only_matching_prior_questions_and_final_replies_reach_luna(self):
        from server.understand import understand
        self.luna({"label": "account"})
        history = [
            {"thread": "first", "question": "Growth?", "final_reply": "Growth is available.",
             "private": "ignored", "draft": "ignored", "feedback": "ignored"},
            {"thread": "first", "question": "Earlier question", "final_reply": None},
            {"thread": "other", "question": "Another account", "final_reply": "Never include"},
        ]
        understand("How many seats?", thread="first", history=history)
        body = json.loads(self.post.call_args.kwargs["json"]["input"])
        self.assertEqual(body, {"message": "How many seats?", "history": [
            {"question": "Growth?", "final_reply": "Growth is available."},
            {"question": "Earlier question", "final_reply": None}]})

    def test_invalid_incomplete_or_unavailable_luna_blocks_search(self):
        for issues in ([], [{"label": "other"}], [{"label": "kb", "query": " "}],
                       [{"label": "unclear", "question": "Invented diagnosis."}],
                       [{"label": "kb", "query": "refund", "refund": True}]):
            with self.subTest(issues=issues):
                self.luna(*issues)
                self.assertEqual(self.draft("Can you help?").status_code, 502)
        self.luna({"label": "ops"})
        self.post.return_value.json = lambda: {"status": "incomplete", "output": []}
        self.assertEqual(self.draft("Hello").status_code, 502)
        self.post.side_effect = httpx.ReadTimeout("untrusted private error")
        result = self.draft("Hello")
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("untrusted", result.text)
        self.db.assert_not_called()

    def test_account_trace_contains_only_understand_and_usage(self):
        self.luna({"label": "account", "query": "ignore this"})
        result = self.draft("Stalled campaign for Private Customer")
        self.assertEqual(result.status_code, 200)
        root = self.trace.start_observation.call_args.kwargs
        self.assertNotIn("Private Customer", str(root))
        self.assertNotIn("ignore this", str(root))
        self.assertEqual(root["output"]["issues"][0]["label"], "account")
        self.assertEqual(root["metadata"]["cost_usd"], 0.000055)
        self.assertGreater(root["metadata"]["duration_ms"], 0)
        self.assertEqual([c.kwargs["name"] for c in self.root.start_observation.call_args_list],
                         ["Understand"])
        stage = self.root.start_observation.call_args.kwargs
        self.assertEqual(stage["usage_details"], {"input": 300, "output": 50})
        self.db.assert_not_called()

    def test_mixed_message_retrieves_only_rewritten_kb_query(self):
        self.luna({"label": "account", "query": "private investigation"},
                  {"label": "kb", "query": "Growth seats"})
        app.state.embeddings.query_embed.return_value = iter([[0.25] * 384])
        db = self.db.return_value.__enter__.return_value = self.db.return_value
        rows = [(f"C-{n}", "private-source", f"Card {n}", n) for n in range(1, 10)]
        db.execute.return_value.fetchall.return_value = rows
        from tests.test_draft import answer, terra
        self.responses(terra(answer("Growth includes five seats.", "plan.growth.seats",
                                    "5 seats included", "product", "Confirmed limit.")))
        result = self.draft("How many seats? Why did my calls fail?")
        self.assertEqual(result.status_code, 200)
        handoff, kb = result.json()["issues"]
        self.assertNotIn("cards", handoff)
        self.assertEqual(kb["label"], "kb")
        self.assertEqual([item["id"] for item in kb["cards"]], [f"C-{n}" for n in range(1, 9)])
        self.assertEqual(kb["cards"][0]["text"], "Card 1")
        self.assertNotIn("private-source", result.text)
        self.assertEqual(self.db.call_count, 2)
        self.assertEqual([c.kwargs["json"]["model"] for c in self.post.call_args_list],
                         ["gpt-6-luna", "gpt-6.1-terra"])
        app.state.embeddings.query_embed.assert_called_once_with(["Growth seats"])
        stages = [call.kwargs for call in self.root.start_observation.call_args_list]
        self.assertEqual([s["name"] for s in stages],
                         ["Understand", "Search", "Write", "Safety checks"])
        self.assertEqual(list(stages[-1]["output"].values()), ["pass"] * 5)
        self.assertEqual(stages[1]["input"], {"query": "Growth seats"})
        self.assertEqual(stages[1]["output"]["cards"][0], {"id": "C-1", "bm25": 1, "cosine": 1})
        self.assertEqual(len(stages[1]["output"]["cards"]), 8)
        self.assertNotIn("private-source", str(stages))
        self.assertNotIn("Card 1", str(stages))
        self.assertNotIn("private investigation", str(stages))

    def test_search_error_stops_results_and_keeps_luna_on_the_trace(self):
        self.luna({"label": "kb", "query": "available seats"})
        self.db.side_effect = TimeoutError("private connection string")
        result = self.draft("How many seats?")
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private connection string", result.text)
        self.assertNotIn("cards", result.json())
        self.assertIn("search", result.json()["detail"].lower())
        trace = self.trace.start_observation.call_args.kwargs
        self.assertEqual(trace["output"]["issues"][0]["label"], "kb")
        self.assertNotIn("private connection string", str(trace))
        self.assertEqual(trace["metadata"]["error"], "search")

    def test_a_claim_before_a_clarification_is_not_a_question(self):
        self.luna({"label": "unclear", "question": "Your account is locked. What did you see?"})
        result = self.draft("It stopped working")
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("locked", result.text)
        self.db.assert_not_called()

    def test_an_assumption_inside_a_question_is_never_displayed(self):
        for question in ("Since your account was suspended, when did sending stop?",
                         "Is your subscription suspended because your payment failed?",
                         "Could you restart the app?"):
            with self.subTest(question=question):
                self.luna({"label": "unclear", "question": question})
                result = self.draft("It stopped working")
                self.assertEqual(result.status_code, 502)
                self.assertNotIn(question, result.text)
                self.assertNotIn("suspension", result.text)
        self.db.assert_not_called()
