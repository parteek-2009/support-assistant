import contextlib
import io
import json
import unittest
from pathlib import Path

from server.evidence import confirmed_rows, conversation_flags, facts, flags, valid_section
from tests.check_evidence import audit, check, project_id


def local_cards():
    return [json.loads(line) for line in Path("kb/cards.jsonl").read_text("utf-8-sig").splitlines()]


def inventory_rows(cards):
    return [(c["id"], c["kind"], c["source"], c["text"], c["promise"]) for c in cards]


class EvidenceTests(unittest.TestCase):
    def test_only_confirmed_rows_survive_verbatim(self):
        row = "| growth | $129 (was $99) | confirmed | doc | Tara |  keep  |"
        self.assertEqual(confirmed_rows([row, row.replace("confirmed", "unconfirmed")]), [row])

    def test_inventory_rejects_missing_unconfirmed_rows(self):
        with self.assertRaises(ValueError):
            facts([s for s in Path("kb/facts.md").read_text("utf-8-sig").splitlines()
                   if "| unconfirmed |" not in s])

    def test_contacts_exclude_dates(self):
        self.assertIn("contact", flags("a@example.org"))
        self.assertIn("contact", flags("+1 (212) 555-0100"))
        self.assertNotIn("contact", flags("2026-09-01"))

    def test_old_price(self):
        self.assertIn("historical price", flags("Growth costs $99/month"))

    def test_promise(self):
        self.assertIn("promise", flags("I'll email you tomorrow"))
        self.assertNotIn("promise", flags("not guaranteed"))

    def test_greeting(self):
        self.assertIn("greeting", flags("Hi there,"))

    def test_quotes(self):
        self.assertIn("quoted duplicate", flags("Answer\n> previous"))

    def test_internal(self):
        self.assertIn("internal note", flags("Internal note: escalate"))

    def test_unresolved(self):
        self.assertIn("unresolved signal", flags("Still not working"))

    def test_document_conditions(self):
        page = "# FAQ\n**When?**\nOnly if approved.\n## Other\nNever"
        self.assertTrue(valid_section(page, "When?", "When?\n\nOnly if approved."))
        self.assertFalse(valid_section(page, "When?", "When?\n\nApproved."))

    def test_conversation_source(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Help?"},
            {"from": "B", "text": "Only after approval.\n> Never."}])
        self.assertEqual(list(conversation_flags(row, "Help?\n\nOnly after approval.")), [])
        self.assertIn("answer mismatch", conversation_flags(row, "Help?\n\nNever."))

    def test_resolution_needs_issue_review(self):
        row = dict(customer="A", solved=False, messages=[])
        self.assertIn("thread not marked solved", conversation_flags(row, "Q\n\nA"))

    def test_policy_conflict(self):
        self.assertIn("review Starter seats", flags("Starter includes 3 seats"))

    def test_trial(self):
        self.assertIn("historical trial", flags("trial is 14 days"))

    def test_rollover(self):
        self.assertIn("review rollover", flags("Unused credits roll over"))

    def test_expiry(self):
        self.assertIn("review top-up expiry", flags("Top-up credits reset at renewal"))

    def test_inventory_requires_baseline(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            check([])

    def test_missing_project_stops_before_connecting(self):
        with self.assertRaises(SystemExit):
            project_id([])


    def test_local_inventory_audits_all_sources(self):
        cards = local_cards()
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            findings = audit(inventory_rows(cards))
        self.assertIn("review rollover", findings["C-0076"])
        self.assertIn("review Starter seats", findings["doc-faq-4"])
        self.assertIn("Eligible matches: 133", report.getvalue())

    def test_smtp_code_is_not_a_phone(self):
        self.assertNotIn("contact", flags("550-5.7.26"))

    def test_masked_question_matches_original(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Call +1 212 555 0100 or a@example.org"},
            {"from": "B", "text": "OK"}])
        self.assertEqual(list(conversation_flags(row, "Call [phone] or [email]\n\nOK")), [])

    def test_faq_question_is_not_a_rollover_claim(self):
        self.assertNotIn("review rollover", flags("Do unused credits carry over?\n\nNo."))

    def test_waiting_leads_are_not_an_unresolved_issue(self):
        self.assertNotIn("unresolved signal", flags("everyone still waiting for step 2 gets the fixed one"))

    def test_selected_sentences_in_original_order(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Failed. Forwarded error below. 550-5.7.26"},
            {"from": "B", "text": "OK"}])
        self.assertEqual(list(conversation_flags(row, "Failed. 550-5.7.26\n\nOK")), [])
        self.assertIn("question mismatch", conversation_flags(row, "550-5.7.26 Failed.\n\nOK"))

    def test_duplicate_inventory_ids(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            check([("x", "conversation")] * 133 + [("y", "doc")] * 48)

    def test_fact_status_cannot_be_unknown(self):
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        with self.assertRaises(ValueError):
            facts(lines + ["| extra | v | pending | s | o | |"])

    def test_removed_condition_differs_from_reviewed_card(self):
        cards = local_cards()
        changed = next(c for c in cards if c["id"] == "C-0076")
        changed["text"] = changed["text"].split("so you")[0].strip()
        with contextlib.redirect_stdout(io.StringIO()):
            report = audit(inventory_rows(cards))
        self.assertIn("changed since card preparation", report["C-0076"])

    def test_mixed_thread_requires_issue_review(self):
        cards = local_cards()
        with contextlib.redirect_stdout(io.StringIO()):
            report = audit(inventory_rows(cards))
        self.assertTrue(any("thread label" in reason for reason in report.get("C-0003", [])))

    def test_fact_sheet_keeps_both_historical_exceptions(self):
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        rows = facts(iter(lines))
        self.assertEqual(len(rows), 82)
        self.assertEqual(rows, [s for s in lines if "| confirmed |" in s])
        self.assertFalse(any("| unconfirmed |" in s for s in rows))
        self.assertTrue(any("$99 until 2026-09-01" in s for s in rows))
        self.assertTrue(any("14 days until 2026-08-01" in s for s in rows))
