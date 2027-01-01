"""Verify only this run's fictional turns in Neon and Langfuse. No paid requests."""
import json
import logging
import time
import unittest
from pathlib import Path

from dotenv import load_dotenv

from server.tracing import trace_client
from tests.check_masking import EMAIL, PHONE, check_private_data
from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra


def run(case):
    logging.disable(logging.CRITICAL)
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    print("Fictional Neon writes rolled back and absence verified. Model usage simulated.")


class Live(TurnCase):
    def setUp(self):
        super().setUp()
        self.live = trace_client()
        self.assertIsNotNone(self.live, "Langfuse not configured")
        self.client.app.state.tracing = self.live

    def observations(self, trace_id, count):
        self.live.flush()
        for _ in range(20):
            rows = self.live.api.observations.get_many(
                trace_id=trace_id, fields="core,basic,io,metadata,model,usage").data
            # The observations can appear before all their metadata is readable.
            timed = all(r.metadata and "duration_ms" in r.metadata for r in rows if r.type != "EVENT")
            if len(rows) >= count and timed and any(r.name == "Vesper" and "outcome" in r.metadata for r in rows):
                break
            time.sleep(1)
        self.assertEqual(len(rows), count, "Incomplete Langfuse trace")
        for row in rows:
            self.assertEqual(row.trace_id, trace_id)
            check_private_data(row.model_dump())
        return rows

    def verify_attempts(self, outcome):
        first = terra(answer(f"Starter for {EMAIL}.", "C-999", "unknown", "product"))
        final = (answer(f"Growth for {PHONE}.", None, kind="product") if outcome == "failed"
                 else answer(f"Growth has five seats for {PHONE}.", "plan.growth.seats", "5 seats", "product"))
        outputs = [terra(final)] if outcome == "passed" else [first, terra(final)]
        before = self.post.call_count
        result = self.generate(*outputs)
        count = len(outputs)
        self.assertEqual(self.post.call_count - before, count + 1)
        rows = self.database.execute("""
            SELECT text, private_note, final_text, attempts, duration_ms, cost_usd,
                   questions, citations, done_at
            FROM messages WHERE role = 'assistant' AND conversation_id =
              (SELECT conversation_id FROM messages WHERE id = %s)
        """, (result["id"],)).fetchall()
        self.assertEqual(len(rows), 1)
        text, note, saved, attempts, duration, cost, _, _, done = rows[0]
        self.assertNotIn(EMAIL, str(rows))
        self.assertEqual(len(attempts), 1)
        self.assertEqual(text, final["sentences"][0]["text"])
        self.assertIsNone(saved)
        self.assertIsNone(done)
        if outcome == "failed":
            self.assertEqual(note, "Missing citation on an answer.")
            self.assertNotIn("reply", result)
        else:
            self.assertEqual(result["reply"]["sentences"], final["sentences"])
        trace_id = attempts[0]["trace_id"]
        self.assertRegex(trace_id or "", r"^[a-f0-9]{32}$")
        print(f"{outcome} · trace {trace_id}", flush=True)
        observations = self.observations(trace_id, 3 + 2 * count)
        root, = [r for r in observations if r.name == "Vesper"]
        self.assertEqual(root.metadata["outcome"], outcome)
        self.assertEqual(duration, round(float(root.metadata["duration_ms"])))
        self.assertGreater(duration, 0)
        self.assertAlmostEqual(float(cost), 0.000055 + count * 0.007)
        self.assertAlmostEqual(float(root.metadata["cost_usd"]), float(cost))
        luna, = [r for r in observations if r.name == "Understand"]
        search, = [r for r in observations if r.name == "Search"]
        self.assertGreater(float(search.metadata["duration_ms"]), 0)
        self.assertAlmostEqual(luna.total_cost, 0.000055)
        self.assertEqual(luna.usage_details["input"], 300)
        self.assertEqual(luna.usage_details["output"], 50)
        for number in range(1, count + 1):
            stages = [r for r in observations if int(r.metadata.get("attempt", 0)) == number]
            write, = [r for r in stages if r.name == "Write"]
            checks, = [r for r in stages if r.name == "Safety checks"]
            self.assertGreater(float(write.metadata["duration_ms"]), 0)
            self.assertGreater(float(checks.metadata["duration_ms"]), 0)
            self.assertEqual(write.usage_details["input"], 5000)
            self.assertEqual(write.usage_details["output"], 400)
            self.assertAlmostEqual(write.total_cost, 0.007)
            self.assertIn("[email]" if number < count else "[phone]", write.output)
            expected = dict.fromkeys(("quotes", "sources", "amounts", "citations", "promises"), "pass")
            if number < count:
                expected.update(sources="Unavailable source ID.",
                                quotes="Quote missing or changed in the cited source.")
            elif outcome == "failed":
                expected["citations"] = "Missing citation on an answer."
            else:
                self.assertIn("plan.growth.seats", str(write.metadata["sources"]))
            self.assertEqual(json.loads(checks.output), expected)
        print(f"One Neon draft, {count} masked attempt(s), five checks each, {duration}ms, ${cost}.")
        return result, trace_id


class Readback(Live):
    def test_attempts(self):
        self.verify_attempts("passed")
        self.verify_attempts("corrected")
        failed, trace_id = self.verify_attempts("failed")
        url = "/api/messages/" + failed["id"]
        note = f"Contact {EMAIL} about {PHONE}."
        self.assertEqual(self.client.post(url + "/comment", json={"text": note}).status_code, 200)
        self.assertEqual(self.client.get(url).json()["review"]["comments"], [note])
        rows = self.observations(trace_id, 8)
        event, = [r for r in rows if r.name == "Private feedback"]
        self.assertIn("[email]", event.output)
        self.assertIn("[phone]", event.output)
        self.assertFalse(self.live.api.scores.get_many(trace_id=trace_id).data)
        print("Failed draft retained a private comment. Original trace contains one masked event and no score.")


if __name__ == "__main__":
    run(Readback)
