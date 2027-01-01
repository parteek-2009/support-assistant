import json
from pathlib import Path

from server.evidence import facts
from tests.test_routing import DraftCase


def answer(text="New Growth subscriptions cost $129/month in USD.", source="plan.growth.price",
           quote="$129 per month", kind="policy", note="Current price confirmed."):
    citations = [{"id": source, "quote": quote}] if source else []
    return {"kind": kind, "note": note,
            "sentences": [{"text": text, "citations": citations}] if text else []}


def terra(*answers):
    return {"answers": list(answers), "confidence": "High"}


class Draft(DraftCase):
    def test_new_growth_reply_is_checked_cited_and_separate_from_private_context(self):
        message = "What does a new Growth subscription cost monthly?"
        self.kb({"label": "kb", "query": "Growth monthly price"})
        price = answer()
        price["sentences"][0]["citations"].append(
            {"id": "billing.currency", "quote": "Prices and charges are in USD only"})
        self.responses(terra(price))
        response = self.draft(message)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["reply"], {"sentences": price["sentences"], "confidence": "High"})
        self.assertEqual(result["issues"][0]["private_reason"], "Current price confirmed.")
        luna, writer = [c.kwargs["json"] for c in self.post.call_args_list]
        self.assertEqual(json.loads(luna["input"]), {"message": message, "history": []})
        self.assertEqual(writer["model"], "gpt-6.1-terra")
        self.assertFalse(writer["store"])
        payload = json.loads(writer["input"])
        self.assertEqual(payload["message"], message)
        self.assertEqual(payload["history"], [])
        self.assertEqual(payload["issues"], [{"label": "kb", "query": "Growth monthly price"}])
        self.assertEqual(payload["cards"][0], result["issues"][0]["cards"])
        self.assertEqual(len(payload["cards"][0]), 8)
        rows = facts(Path("kb/facts.md").read_text("utf-8").splitlines())
        self.assertEqual(payload["facts"], rows)
        self.assertNotIn("private-source", writer["input"])

    def test_invalid_terra_output_is_withheld(self):
        self.kb({"label": "kb", "query": "Growth"})
        self.responses(terra(answer(text="   ")))
        result = self.draft("Growth?")
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("Current price", result.text)

    def test_runtime_package_contains_only_the_original_confirmed_rows(self):
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        # Run the same export used by the image build, with no network or Docker service.
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "confirmed.txt"
            subprocess.run([sys.executable, "-m", "server.draft", str(target)], check=True)
            rows = facts(Path("kb/facts.md").read_text("utf-8").splitlines())
            self.assertEqual(target.read_text("utf-8").splitlines(), rows)

    def test_clarification_passes_the_five_checks_without_a_writer_or_citation(self):
        self.luna({"label": "unclear", "question": "What happens when you try to use a sender?"})
        result = self.draft("My senders aren't working.").json()
        self.assertEqual(result["reply"]["sentences"], [
            {"text": "What happens when you try to use a sender?", "citations": []}])
        self.assertEqual(self.post.call_count, 1)
        self.assertEqual(self.root.start_observation.call_args.kwargs["name"], "Safety checks")
        self.assertEqual(len(self.root.start_observation.call_args.kwargs["output"]), 5)

    def test_both_models_receive_only_prior_questions_and_final_replies_for_this_thread(self):
        from server.app import generate_reply

        self.kb({"label": "kb", "query": "Growth monthly"})
        self.responses(terra(answer()))
        history = [{"thread": "T", "question": "Plans?", "final_reply": "Growth is available.",
                    "private": "hidden", "feedback": "ignored"},
                   {"thread": "other", "question": "Another customer"}]
        generate_reply("Monthly?", self.client.app.state.embeddings, {}, thread="T", history=history)
        for request in self.post.call_args_list:
            self.assertEqual(json.loads(request.kwargs["json"]["input"])["history"],
                             [{"question": "Plans?", "final_reply": "Growth is available."}])
