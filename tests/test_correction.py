import json

from tests.test_draft import answer, terra
from tests.test_routing import DraftCase


class Correction(DraftCase):
    def attempt(self, second):
        self.kb({"label": "kb", "query": "Growth seats"})
        first = answer("Growth for first@example.org includes five seats.", "C-999",
                       "5 seats", "product", "First private explanation.")
        self.responses(terra(first), terra(second))
        return self.draft("How many seats on Growth?")

    def test_one_correction_reuses_every_input_and_masks_both_attempts(self):
        final = answer("Growth includes five seats. +1 (212) 555-0123", "plan.growth.seats",
                       "5 seats included", "product", "Confirmed seat allowance.")
        result = self.attempt(final)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["reply"]["sentences"], final["sentences"])
        self.assertIn("source", result.json()["correction"].lower())
        self.assertNotIn("first@example", result.text)
        _, first, second = [json.loads(c.kwargs["json"]["input"]) for c in self.post.call_args_list]
        self.assertIn("first@example", str(second.pop("failed_draft")))
        self.assertIn("sources", second.pop("failures"))
        self.assertEqual(second, first)
        self.assertEqual(len(second["facts"]), 82)
        self.assertEqual(self.db.call_count, 2)
        stages = [c.kwargs for c in self.root.start_observation.call_args_list]
        self.assertEqual([s["name"] for s in stages],
                         ["Understand", "Search", "Write", "Safety checks", "Write", "Safety checks"])
        self.assertIn("[email]", stages[2]["output"])
        self.assertIn("[phone]", stages[4]["output"])
        self.assertNotIn("first@", str(self.trace.mock_calls))
        self.assertNotIn("555-0123", str(self.trace.mock_calls))
        self.assertIn("Unavailable", stages[3]["output"]["sources"])
        for i, n in [(2, 1), (4, 2)]:
            self.assertEqual(stages[i]["metadata"]["attempt"], n)
            self.assertEqual(stages[i]["usage_details"], {"input": 5000, "output": 400})
            self.assertEqual(stages[i]["cost_details"], {"total": 0.007})
            self.assertGreater(stages[i]["metadata"]["duration_ms"], 0)
            self.assertEqual(len(stages[i+1]["output"]), 5)
        self.assertEqual(self.trace.start_observation.call_count, 1)
        self.assertAlmostEqual(self.trace.start_observation.call_args.kwargs["metadata"]["cost_usd"],
                               0.014055)

    def test_second_failure_is_only_returned_privately_even_without_a_citation(self):
        second = answer("Second attempt for user@example.org.", None, kind="product")
        result = self.attempt(second)
        self.assertEqual(result.status_code, 200)
        self.assertNotIn("first@example", result.text)
        self.assertNotIn("First private", result.text)
        self.assertNotIn("reply", result.json())
        failure = result.json()["failure"]
        self.assertEqual(failure["text"], "Second attempt for user@example.org.")
        self.assertEqual(failure["confidence"], "Not sure")
        self.assertIn("citation", failure["reason"])
        self.assertEqual(self.post.call_count, 3)
        self.assertNotIn("user@example", str(self.trace.mock_calls))

    def test_retry_outcome_and_references_are_present_without_source_text_or_raw_ids(self):
        final = answer("Growth has five seats.", "plan.growth.seats",
                       "5 seats included", "product", "Confirmed seat allowance.")
        self.attempt(final)
        trace = self.trace.start_observation.call_args.kwargs
        self.assertEqual(trace["metadata"]["outcome"], "corrected")
        writes = [c.kwargs for c in self.root.start_observation.call_args_list
                  if c.kwargs["name"] == "Write"]
        self.assertEqual(writes[1]["metadata"]["sources"], ["plan.growth.seats"])
        self.assertNotIn("C-999", str(writes))
        self.assertNotIn("private-source", str(writes))
