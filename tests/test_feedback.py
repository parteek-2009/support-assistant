from tests.test_attempts import TurnCase
from tests.test_draft import answer, terra


class Feedback(TurnCase):
    def test_chat_comment_is_saved_once_without_model_calls_or_a_rating(self):
        draft = self.generate(terra(answer()))
        url = "/api/messages/" + draft["id"]
        comment = "Keep your replies shorter"
        self.assertEqual(self.client.post(url + "/comment", json={"text": comment}).status_code, 200)
        saved = self.client.get(url).json()
        self.assertEqual(saved["review"]["comments"], [comment])
        self.assertIsNone(saved["review"]["rating"])
        self.assertIsNone(saved["final_text"])
        self.assertEqual(self.post.call_count, 2)

    def test_down_requires_feedback_for_the_current_rating_only(self):
        url = "/api/messages/" + self.generate(terra(answer()))["id"]
        self.client.post(url + "/comment", json={"text": "Prior comment"})
        rating = self.client.post(url + "/rating", json={"rating": "down"})
        self.assertEqual(rating.status_code, 200)
        version = rating.json()["version"]
        self.assertIsNone(rating.json()["reason"])
        reason = {"text": "Missed a condition", "version": version}
        self.assertEqual(self.client.post(url + "/comment", json=reason).json()["reason"], reason["text"])
        self.client.post(url + "/rating", json={"rating": "up"})
        again = self.client.post(url + "/rating", json={"rating": "down"}).json()
        self.assertIsNone(again["reason"])
        self.assertEqual(again["comments"], ["Prior comment", "Missed a condition"])
        self.assertEqual(self.client.post(url + "/comment", json=reason).status_code, 409)

    def test_done_links_one_masked_score_to_the_original_trace_without_learning(self):
        url = "/api/messages/" + self.generate(terra(answer()))["id"]
        version = self.client.post(url + "/rating", json={"rating": "up"}).json()["version"]
        data = {"version": version, "text": "Growth for editor@example.org",
                "comment": "Keep your replies shorter. +1 (212) 555-0123"}
        self.assertEqual(self.client.post(url + "/done", json=data).status_code, 200)
        self.assertEqual(self.client.post(url + "/done", json=data).status_code, 409)
        self.trace.create_score.assert_called_once()
        score = self.trace.create_score.call_args.kwargs
        self.assertEqual((score["trace_id"], score["value"]), ("fixture", 1))
        self.assertIn("[email]", str(score))
        self.assertIn("[phone]", str(score))
        self.assertNotIn("editor@", str(score))
        self.assertNotIn("555-0123", str(score))
        self.assertEqual(self.post.call_count, 2)
        self.generate(terra(answer()))
        for call in self.post.call_args_list[2:]:
            self.assertNotIn("Keep your replies shorter", str(call))
            self.assertNotIn("editor@", str(call))

    def test_unavailable_tracing_does_not_prevent_a_save(self):
        self.client.app.state.tracing = None
        url = "/api/messages/" + self.generate(terra(answer()))["id"]
        rating = self.client.post(url + "/rating", json={"rating": "up"}).json()
        data = {"version": rating["version"], "text": "A final reply.", "comment": "Keep it short."}
        self.assertEqual(self.client.post(url + "/done", json=data).status_code, 200)
        saved = self.client.get(url).json()
        self.assertEqual(saved["final_text"], data["text"])
        self.assertEqual(saved["review"]["comments"], [data["comment"]])
        self.assertAlmostEqual(float(saved["timing"]["cost_usd"]), 0.007055)
        self.trace.create_score.assert_not_called()

    def test_twice_failed_draft_accepts_a_private_comment_without_becoming_a_reply(self):
        invalid = terra(answer("Unknown source.", "C-999", "unknown", "product"))
        draft = self.generate(invalid, terra(answer("No citation.", None, kind="product")))
        url = "/api/messages/" + draft["id"]
        note = "The explanation missed a condition."
        response = self.client.post(url + "/comment", json={"text": note})
        self.assertEqual(response.status_code, 200)
        saved = self.client.get(url).json()
        self.assertEqual(saved["review"]["comments"], [note])
        self.assertIsNone(saved["review"]["rating"])
        self.assertEqual(saved["failure"], draft["failure"])
        self.assertNotIn("reply", saved)
        self.assertIsNone(saved["final_text"])
        self.assertEqual(self.client.post(url + "/rating", json={"rating": "up"}).status_code, 409)
        self.assertEqual(self.post.call_count, 3)
        self.trace.create_score.assert_not_called()

    def test_failed_draft_comment_reaches_its_trace_masked_and_without_a_score(self):
        bad = terra(answer("Unknown source.", "C-999", "unknown", "product"))
        draft = self.generate(bad, bad)
        url = "/api/messages/" + draft["id"]
        note = "Contact editor@example.org about +1 (212) 555-0123."
        self.assertEqual(self.client.post(url + "/comment", json={"text": note}).status_code, 200)
        self.trace.create_event.assert_called_once()
        event = self.trace.create_event.call_args.kwargs
        self.assertEqual(event["trace_context"]["trace_id"], "fixture")
        self.assertIn("[email]", event["output"])
        self.assertIn("[phone]", event["output"])
        self.assertNotIn("editor@", str(event))
        self.assertNotIn("555-0123", str(event))
        self.trace.create_score.assert_not_called()
