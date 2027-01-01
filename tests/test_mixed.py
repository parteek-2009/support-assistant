import json
from threading import Barrier

from tests.test_draft import answer, terra
from tests.test_routing import DraftCase


class Mixed(DraftCase):
    def test_parallel_independent_questions_keep_their_order_in_one_reply(self):
        self.kb({"label": "kb", "query": "Growth price"}, {"label": "kb", "query": "Trial length"})
        overlap = Barrier(2, timeout=2)

        def embed(queries):
            overlap.wait()
            return iter([[0.25] * 384])

        self.client.app.state.embeddings.query_embed.side_effect = embed
        trial = answer("The trial lasts seven days.", "trial.length_days", "7 days")
        self.responses(terra(answer(), trial))
        response = self.draft("How much is Growth? And how long is the trial?")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reply"]["sentences"], answer()["sentences"] + trial["sentences"])
        self.assertEqual(self.post.call_count, 2)
        groups = json.loads(self.post.call_args.kwargs["json"]["input"])["cards"]
        self.assertEqual([len({c["id"] for c in group}) for group in groups], [8, 8])

    def test_third_invite_keeps_context_and_excluded_faq_conflict_is_private(self):
        message = "How does Growth compare to Starter? I get Seat limit reached inviting a third person."
        self.kb({"label": "kb", "query": "Starter vs Growth seats, third invite, Seat limit reached"})
        # Only this fictional result set contains the excluded FAQ.
        self.db.return_value.execute.return_value.fetchall.return_value[0] = (
            "doc-faq-4", "fixture", "Starter includes 3 seats. Seat limit reached (2/2).", 1)
        candidate = answer("If you're on Starter, inviting a third person exceeds the two-seat limit.",
                           "plan.starter.seats", "2 seats included", "product",
                           "The three-seat FAQ conflicts with the confirmed rule.")
        self.responses(terra(candidate))
        result = self.draft(message).json()
        self.assertIn("three-seat FAQ", result["issues"][0]["private_reason"])
        self.assertNotIn("2/2", str(result["reply"]))
        self.assertIn("If you're on Starter", result["reply"]["sentences"][0]["text"])
        self.assertEqual(self.db.call_count, 2)
        instructions = self.post.call_args.kwargs["json"]["instructions"]
        self.assertIn("condition", instructions)
        self.assertIn("account", instructions)
        self.assertIn("conflict", instructions)

    def test_unsupported_billing_does_not_hide_an_independent_answer_or_clarification(self):
        question = "Which charge are you referring to?"
        self.kb({"label": "kb", "query": "Growth price"}, {"label": "ops", "refund": True},
                {"label": "kb", "query": "cheques"}, {"label": "unclear", "question": question})
        self.responses(terra(answer(), answer("", kind="unconfirmed_billing", note="No cheque rule.")))
        result = self.draft("Growth? Refund me. Can I pay by cheque? And this charge?").json()
        self.assertEqual(result["reply"]["sentences"],
                         answer()["sentences"] + [{"text": question, "citations": []}])
        self.assertEqual(result["issues"][2]["confidence"], "Not sure")
        self.assertIn("Tara", result["issues"][1]["private_reason"])
        self.assertEqual(self.db.call_count, 4)

    def test_live_gate_rejects_unrelated_or_stale_measurements(self):
        from tests.check_mixed import verify, build_id

        with self.assertRaisesRegex(ValueError, "build"):
            verify({"build": "older"}, "mixed")
        with self.assertRaisesRegex(ValueError, "message"):
            verify({"build": build_id(), "message": "Different question"}, "dependent")

    def test_gate_demands_real_outcomes_and_not_just_a_match_on_the_build(self):
        from tests.check_mixed import CASES, build_id, verify

        row = {"message": CASES["mixed"], "build": build_id()}
        with self.assertRaisesRegex(ValueError, "routing"):
            verify(row, "mixed")

    def test_live_gate_rejects_a_handoff_in_the_customer_reply(self):
        from tests.check_mixed import CASES, build_id, verify

        row = {"message": CASES["mixed"], "build": build_id(), "labels": ["kb", "account"],
               "reply": "Growth costs $129/month in USD. Check your call logs.",
               "private": "Account logs are needed."}
        with self.assertRaisesRegex(ValueError, "customer"):
            verify(row, "mixed")

    def test_live_gate_requires_overlapping_independent_searches_and_passing_checks(self):
        from tests.check_mixed import CASES, build_id, verify

        row = {"message": CASES["independent"], "build": build_id(), "labels": ["kb", "kb"],
               "reply": "Growth is $129/month and the trial lasts 7 days.",
               "searches": [{"ids": [f"C-{n}" for n in range(8)], "start_ms": start, "duration_ms": 10}
                            for start in [0, 20]]}
        with self.assertRaisesRegex(ValueError, "overlap"):
            verify(row, "independent")
        row["searches"][1]["start_ms"] = 5
        with self.assertRaisesRegex(ValueError, "checked"):
            verify(row, "independent")

    def test_recorded_case_excludes_raw_cards_and_matches_the_gate(self):
        from server.app import generate_reply
        from tests.check_mixed import CASES, verify
        from tests.measure_mixed import observation

        self.kb({"label": "kb", "query": "Growth monthly"}, {"label": "account"})
        self.responses(terra(answer()))
        trace = {}
        result = generate_reply(CASES["mixed"], self.client.app.state.embeddings, trace)
        row = observation("mixed", result, trace, 25)
        verify(row, "mixed")
        self.assertNotIn("private-source", str(row))
        self.assertNotIn("Card 1", str(row))

    def test_live_measurement_refuses_a_request_outside_the_remaining_budget(self):
        from tests.measure_mixed import reserve

        with self.assertRaisesRegex(ValueError, "budget"):
            reserve({"model": "gpt-6.1-terra", "input": "test"}, 0.0001)

    def test_duplicate_evidence_across_searches_must_agree(self):
        from unittest.mock import Mock
        from server.search import KEYWORD

        self.kb({"label": "kb", "query": "one"}, {"label": "kb", "query": "two"})
        model = self.client.app.state.embeddings
        model.query_embed.side_effect = lambda q: iter([[0.2 if q[0] == "one" else 0.4] * 384])

        def execute(sql, params):
            rows = [] if sql == KEYWORD else [
                (f"C-{n}", "fixture", f"Card {n} {params[0][:6]}", n) for n in range(8)]
            return Mock(fetchall=lambda: rows)

        self.db.return_value.execute.side_effect = execute
        self.responses(terra(answer(), answer()))
        self.assertEqual(self.draft("Two questions").status_code, 503)

    def test_invite_gate_checks_the_condition_limit_and_consequence_together(self):
        from tests.check_mixed import CASES, build_id, verify

        row = {"message": CASES["dependent"], "build": build_id(), "labels": ["kb"],
               "searches": [{"ids": [f"C-{n}" for n in range(8)], "start_ms": 0, "duration_ms": 10}],
               "cost_usd": 0.006, "duration_ms": 100,
               "attempts": [{"sources": ["plan.starter.seats"],
                             "checks": dict(sources=None, quotes=None, promises=None,
                                            amounts=None, citations=None)}]}
        for text in ("If you are on Starter, a third invitation would exceed the two-seat limit.",
                     "If you’re using Starter, it includes 2 seats, so you can't invite a third person.",
                     "Starter includes two seats. If you're on Starter, a third person would exceed that limit."):
            with self.subTest(valid=text):
                verify(dict(row, reply=text), "dependent")
        for text in ("If you need help, Starter has three seats and you used two.",
                     "If you're on Starter, it has three seats and Growth has two seats, so a third invite is blocked.",
                     "If you're on Starter, a third invite would not exceed the two-seat limit.",
                     "If you're on Starter, two seats are included. You've used both. A third invite is blocked.",
                     "If you are on Starter, three seats are included and two are taken.",
                     "If you're on Starter, two seats are included. Growth has a third seat.",
                     "If you're on Starter, the two-seat limit prevents a third invite. You used both seats.",
                     "You’re on Starter. If you add a third person, you exceed the two-seat limit."):
            with self.subTest(invalid=text), self.assertRaises(ValueError):
                verify(dict(row, reply=text), "dependent")
