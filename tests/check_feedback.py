"""Read back a fictional review on its original trace. No model requests."""
import time
from pathlib import Path

from tests.check_attempts import Live, run
from tests.check_masking import EMAIL, PHONE, check_private_data
from tests.test_draft import answer, terra


class FeedbackReadback(Live):
    def knowledge(self):
        # Return a fingerprint, never the contents of a card.
        cards, = self.database.execute(
            "SELECT md5(string_agg(md5(c::text), '' ORDER BY id)) FROM public.cards c").fetchone()
        return cards, Path("kb/facts.md").read_bytes()

    def test_review(self):
        before = self.knowledge()
        result, trace_id = self.verify_attempts("passed")
        url = "/api/messages/" + result["id"]
        comment = "Keep your replies shorter"
        self.assertEqual(self.client.post(url + "/comment", json={"text": comment}).status_code, 200)
        rating = self.client.post(url + "/rating", json={"rating": "down"}).json()
        edited = f"Growth for {EMAIL}."
        reason = f"Contact {PHONE}"
        done = self.client.post(url + "/done", json={
            "text": edited, "comment": reason, "version": rating["version"]})
        self.assertEqual(done.status_code, 200)
        self.assertEqual(self.post.call_count, 2)
        original, final, attempts = self.database.execute(
            "SELECT text, final_text, attempts FROM messages WHERE id = %s", (result["id"],)).fetchone()
        self.assertEqual(original, result["reply"]["sentences"][0]["text"])
        self.assertEqual(final, edited)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0]["trace_id"], trace_id)
        rows = self.database.execute(
            "SELECT type, rating, feedback_text FROM feedback WHERE message_id = %s", (result["id"],))
        self.assertCountEqual(rows.fetchall(), [("comment", None, comment), ("rating", "down", None),
                                                 ("reason", None, reason)])
        self.live.flush()
        for _ in range(30):
            scores = self.live.api.scores.get_many(trace_id=trace_id, fields="details,subject").data
            if scores:
                break
            time.sleep(1)
        self.assertEqual(len(scores), 1, "Expected one score for this trace")
        score = scores[0]
        check_private_data(score.model_dump())
        self.assertEqual((score.subject.kind, score.subject.id), ("trace", trace_id))
        self.assertEqual(score.id, rating["version"])
        self.assertEqual((score.name, score.data_type, score.value), ("draft_rating", "BOOLEAN", False))
        self.assertIn("[phone]", score.comment)
        self.assertIn("[email]", score.metadata["final_text"])
        self.assertEqual(len(score.metadata["comments"]), 1)
        self.assertIn("replies", score.metadata["comments"][0])
        self.observations(trace_id, 5)

        self.client.app.state.tracing = None
        self.generate(terra(answer()))
        for request in self.post.call_args_list[2:]:
            payload = str(request.kwargs["json"])
            for private in (comment, reason, edited):
                self.assertNotIn(private, payload)
        self.assertTrue(self.knowledge() == before, "Unexpected card or fact change")
        print("One original trace and score. Masked reason, comment and edit. Fresh prompts and KB unchanged.")


if __name__ == "__main__":
    run(FeedbackReadback)
