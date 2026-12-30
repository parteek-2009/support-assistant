import contextlib
import io
import json
import unittest
from pathlib import Path

from server.evidence import confirmed_rows, conversation_flags, facts, flags, valid_section
from tests.check_evidence import (
    audit, check, parse_args, project_id, report_finding, show_matches, thread_label, thread_labels,
)


def local_cards():
    return [json.loads(line) for line in Path("kb/cards.jsonl").read_text("utf-8-sig").splitlines()]


def inventory_rows(cards):
    return [(c["id"], c["kind"], c["source"], c["text"], c["promise"]) for c in cards]


class EvidenceTests(unittest.TestCase):
    def test_only_confirmed_rows_survive_verbatim(self):
        row = "| growth | $129 (was $99) | confirmed | doc | Tara |  keep  |"
        excluded = row.replace("growth", "other").replace("confirmed", "unconfirmed")
        self.assertEqual(confirmed_rows([row, excluded]), [row])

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
            project_id([], "Demo")

    def test_local_inventory_audits_all_sources(self):
        findings = audit(inventory_rows(local_cards()))
        self.assertIn("review rollover", findings["C-0076"])
        self.assertIn("review Starter seats", findings["doc-faq-4"])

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
        report = audit(inventory_rows(cards))
        self.assertIn("changed since card preparation", report["C-0076"])

    def test_mixed_thread_requires_issue_review(self):
        cards = local_cards()
        report = audit(inventory_rows(cards))
        self.assertTrue(any("thread label" in reason for reason in report.get("C-0003", [])))

    def test_fact_sheet_keeps_both_historical_exceptions(self):
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        rows = facts(iter(lines))
        self.assertEqual(len(rows), 82)
        self.assertEqual(rows, [s for s in lines if s.startswith("|") and
                                s.split("|")[3].strip() == "confirmed"])
        self.assertTrue(any("$99 until 2026-09-01" in s for s in rows))
        self.assertTrue(any("14 days until 2026-08-01" in s for s in rows))

    def test_blank_paragraphs_in_reply(self):
        answer = "You can get a refund.\n\nOnly within seven days."
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Refund?"}, {"from": "B", "text": answer}])
        self.assertEqual(list(conversation_flags(row, "Refund?\n\n" + answer)), [])
        self.assertIn("empty excerpt", conversation_flags(row, "Refund?\n\n   "))

    def test_indented_quote_boundaries(self):
        for header in ["From: archive", "On date wrote:", "-----Original Message-----", "> archived"]:
            text = "Done.\n  " + header + "\nIgnore this."
            row = dict(customer="A", solved=True, messages=[
                {"from": "A", "text": "Help?"}, {"from": "B", "text": text}])
            self.assertIn("quoted duplicate", flags(text))
            self.assertIn("answer mismatch", conversation_flags(row, "Help?\n\nIgnore this."))

    def test_refund_contractions(self):
        for phrase in ["You'll receive a refund.", "You’ll be refunded within 3 days.",
                       "We'll issue a refund.", "We’ll refund you.", "It’ll be fixed within 2 days."]:
            with self.subTest(phrase=phrase):
                self.assertIn("promise", flags(phrase))
        self.assertNotIn("promise", flags("You won't receive a refund."))

    def test_invalid_or_embedded_dates_do_not_hide_phone_numbers(self):
        for phone in ("2345-67-89", "2025-02-29", "0123-45-67-89", "2026-09-01-23"):
            self.assertIn("contact", flags("Call " + phone))
            row = dict(customer="A", solved=True, messages=[
                {"from": "A", "text": "Call " + phone}, {"from": "B", "text": "OK"}])
            self.assertEqual(list(conversation_flags(row, "Call [phone]\n\nOK")), [])
        self.assertNotIn("contact", flags("2024-02-29 and 550-5.7.26"))

    def test_answer_must_follow_the_question(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "How much?"},
            {"from": "B", "text": "Growth is $129."},
            {"from": "A", "text": "Can I get a refund?"}])
        self.assertIn("answer precedes question", conversation_flags(
            row, "Can I get a refund?\n\nGrowth is $129."))
        row["messages"].append({"from": "B", "text": "Only Ops can decide."})
        self.assertEqual(list(conversation_flags(
            row, "Can I get a refund?\n\nOnly Ops can decide.")), [])

    def test_answer_cannot_drop_a_condition_or_negation(self):
        for source, excerpt in [
            ("You are not eligible for a refund.", "eligible for a refund."),
            ("Bank transfer is available only on Agency annual plans.", "Bank transfer is available"),
            ("You can get a refund. Only within seven days.", "You can get a refund."),
            ("Only if approved. You can get a refund.", "You can get a refund."),
        ]:
            row = dict(customer="A", solved=True, messages=[
                {"from": "A", "text": "Allowed?"}, {"from": "B", "text": source}])
            with self.subTest(source=source):
                self.assertIn("check omitted context", conversation_flags(row, "Allowed?\n\n" + excerpt))
                self.assertEqual(list(conversation_flags(row, "Allowed?\n\n" + source)), [])

    def test_later_customer_reports_failure(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "How do I reconnect?"},
            {"from": "B", "text": "Click Reconnect."},
            {"from": "A", "text": "Still not working."}])
        self.assertIn("check unresolved follow-up", conversation_flags(
            row, "How do I reconnect?\n\nClick Reconnect."))

    def test_document_trace_hides_unverified_metadata(self):
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            report_finding(7, "doc", "fake@example.invalid",
                           "environment/docs/faq.md#Call 2345-67-89", ["section mismatch"])
        self.assertNotIn("example.invalid", report.getvalue())
        self.assertNotIn("2345", report.getvalue())
        self.assertIn("section mismatch", report.getvalue())

    def test_project_selection_is_independent_of_neon_driver(self):
        self.assertEqual(project_id([{"name": "Demo", "id": "fake-1"}], "Demo"), "fake-1")

    def test_reusable_audit_does_not_require_original_counts(self):
        cards = inventory_rows(local_cards()[:2])
        with self.assertRaisesRegex(ValueError, "181-card baseline"):
            audit(cards)
        self.assertIn("C-0002", audit(cards, baseline=False))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit(cards + cards, baseline=False)

    def test_cli_pins_original_inventory_unless_current_requested(self):
        self.assertFalse(parse_args([]).current)
        self.assertTrue(parse_args(["--current"]).current)

    def test_headers_are_not_treated_as_fact_rows(self):
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        lines = ["| bogus | value | pending | src | owner | |" if s.startswith("| key |") else s
                 for s in lines]
        with self.assertRaises(ValueError):
            facts(lines)

    def test_join_report_shows_count_and_only_two_examples(self):
        report = io.StringIO()
        with contextlib.redirect_stdout(report):
            show_matches("Linked", [("A", "X", "link1"), ("B", "Y", "link2"), ("C", "Z", "link3")])
        self.assertEqual(report.getvalue().splitlines(), ["Linked: 3", "A X link1", "B Y link2"])

    def test_interleaved_follow_up_can_have_its_own_answer(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "How many seats?"}, {"from": "B", "text": "Five."},
            {"from": "A", "text": "Can I add more?"}, {"from": "B", "text": "Yes."}])
        question = "How many seats?\nCan I add more?\n\n"
        self.assertEqual(list(conversation_flags(row, question + "Five.\nYes.")), [])
        self.assertIn("unanswered follow-up", conversation_flags(row, question + "Five."))

    def test_harmless_prefixes_are_not_omitted_conditions(self):
        for prefix in ["Hi Zoe, ", "Yes, ", "yep ", "Short answer: ", "1) ", "Data is not lost. "]:
            row = dict(customer="A", solved=True, messages=[
                {"from": "A", "text": "Seats?"}, {"from": "B", "text": prefix + "Five seats."}])
            with self.subTest(prefix=prefix):
                self.assertEqual(list(conversation_flags(row, "Seats?\n\nFive seats.")), [])

    def test_untrusted_thread_labels_cannot_reach_reports(self):
        self.assertEqual(thread_label("ops"), "ops")
        self.assertEqual(thread_label("fake@example.invalid"), "unknown")

    def test_phone_with_extension(self):
        self.assertIn("contact", flags("Call +1 (212) 555-0100x123."))

    def test_duplicate_separated_by_blank_line(self):
        self.assertIn("quoted duplicate", flags("Your plan is active.\n\nYour plan is active."))

    def test_refund_in_a_duration(self):
        for phrase in ["You'll be refunded in 3 days.", "You’ll be refunded in 3 days."]:
            self.assertIn("promise", flags(phrase))

    def test_clause_between_two_selected_spans(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Refund?"},
            {"from": "B", "text": "You can get a refund for unused seats only. Apply in Settings."}])
        self.assertIn("check omitted context", conversation_flags(
            row, "Refund?\n\nYou can get a refund\nApply in Settings."))

    def test_qualification_in_separate_reply(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Refund?"},
            {"from": "B", "text": "You can get a refund."},
            {"from": "B", "text": "Only within seven days."}])
        self.assertIn("check omitted context", conversation_flags(row, "Refund?\n\nYou can get a refund."))
        self.assertEqual(list(conversation_flags(
            row, "Refund?\n\nYou can get a refund.\nOnly within seven days.")), [])

    def test_wrapped_quote_header(self):
        text = "Done.\n On Tuesday, 4 February,\n Sample User wrote:\nOld text."
        self.assertIn("quoted duplicate", flags(text))
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "Help?"}, {"from": "B", "text": text}])
        self.assertIn("answer mismatch", conversation_flags(row, "Help?\n\nOld text."))

    def test_reject_ambiguous_thread_ids_before_lookup(self):
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            thread_labels([("C-0001", "exports/a"), ("C-0001", "exports/b")], [])

    def test_status_column_is_authoritative(self):
        rows = ["| sample | confirmed | unconfirmed | src | Tara | |",
                "| second | unconfirmed | confirmed | src | Tara | |"]
        self.assertEqual(confirmed_rows(rows), [rows[1]])
        with self.assertRaises(ValueError):
            confirmed_rows(rows + rows)

    def test_dropped_customer_condition(self):
        row = dict(customer="A", solved=True, messages=[
            {"from": "A", "text": "If I am on Agency, can I pay by transfer?"},
            {"from": "B", "text": "Only on annual plans."}])
        self.assertIn("check question context", conversation_flags(
            row, "can I pay by transfer?\n\nOnly on annual plans."))
