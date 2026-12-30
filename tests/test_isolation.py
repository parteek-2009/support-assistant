import unittest
from contextlib import redirect_stdout
from io import StringIO

from server.isolation import check_isolation


class Isolation(unittest.TestCase):
    def setUp(self):
        self.held = [f"C-{n:04}" for n in range(1, 51)]
        self.reference = [(uid, f"exports/calls/{uid}.json") for uid in self.held]
        self.first = "exports/calls/first.json"
        self.second = "exports/calls/second.json"
        self.reference += [("C-0051", self.first), ("C-0052", self.second)]
        # IDs belong to different exports. Only the links identify the same case.
        self.eligible = [("C-0001", self.first), ("C-0002", self.second)]
        self.cards = [
            ("C-0001", "conversation", self.first),
            ("C-0002.2", "conversation", self.second),
            ("doc-help-1", "doc", "environment/docs/help.md#Help"),
        ]
        self.trace = self.enterContext(redirect_stdout(StringIO()))

    def audit(self):
        check_isolation(self.cards, self.held, self.reference, self.eligible)

    def test_empty_inventory_cannot_pass(self):
        self.cards.clear()
        with self.assertRaisesRegex(ValueError, "Empty"):
            self.audit()

    def test_export_identity_must_be_a_valid_id_and_source_link(self):
        for pair in [("C-0001", " "), ("C-0001", "exports/calls/x.json\nprivate text"),
                     ("private text", self.first)]:
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "mapping"):
                self.reference[0] = pair
                self.audit()
        self.assertNotIn("private text", self.trace.getvalue())

    def test_untrusted_ids_cannot_inject_extra_trace_lines(self):
        self.cards[0] = ("C-0001.2\nprivate text", "conversation", self.first)
        with self.assertRaises(ValueError):
            self.audit()
        self.assertNotIn("private text", self.trace.getvalue())

    def test_mislabeled_card_cannot_hide_a_heldout_source(self):
        for kind in ("doc", "other"):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "source"):
                self.cards[-1] = ("doc-help-1", kind, self.reference[0][1])
                self.audit()

    def test_card_id_must_belong_to_its_eligible_source(self):
        self.cards[0] = ("C-0002.3", "conversation", self.first)
        with self.assertRaisesRegex(ValueError, "Card ID"):
            self.audit()

    def test_unresolved_card_stops_ingest_in_either_export(self):
        for rows in (self.reference, self.eligible):
            with self.subTest(size=len(rows)), self.assertRaisesRegex(ValueError, "card mapping"):
                row = rows.pop()
                try:
                    self.audit()
                finally:
                    rows.append(row)

    def test_ambiguous_or_blank_identity_cannot_prove_isolation(self):
        for rows in (self.reference, self.eligible):
            for pair in [(rows[0][0], "exports/calls/other.json"),
                         ("C-0100", rows[0][1]), ("C-0100", ""), (None, self.first)]:
                with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "mapping"):
                    rows.append(pair)
                    try:
                        self.audit()
                    finally:
                        rows.pop()

    def test_more_than_50_rows_with_a_duplicate_is_invalid(self):
        self.held.append(self.held[0])
        with self.assertRaisesRegex(ValueError, "50 unique"):
            self.audit()

    def test_missing_heldout_mapping_stops_ingest(self):
        self.reference.pop(0)
        with self.assertRaisesRegex(ValueError, "held-out mapping"):
            self.audit()
        self.assertIn("Held-out IDs matched: 49", self.trace.getvalue())

    def test_planted_heldout_link_under_another_card_id_stops_ingest(self):
        self.cards.append(("C-0099.2", "conversation", self.reference[0][1]))
        with self.assertRaisesRegex(ValueError, "Held-out overlap"):
            self.audit()
        self.assertIn("Overlap by ID: 1\nOverlap by link: 1", self.trace.getvalue())

    def test_clean_cards_match_by_link_even_when_ids_differ(self):
        self.audit()
        trace = self.trace.getvalue()
        self.assertIn("Held-out IDs matched: 50\nC-0001 exports/calls/C-0001.json\n"
                      "C-0002 exports/calls/C-0002.json", trace)
        self.assertIn("Reference matches: 2\nC-0001 C-0051 exports/calls/first.json\n"
                      "C-0002.2 C-0052 exports/calls/second.json", trace)
        self.assertIn("Eligible matches: 2\nC-0001 C-0001 exports/calls/first.json\n"
                      "C-0002.2 C-0002 exports/calls/second.json", trace)
        self.assertIn("Overlap by ID: 0\nOverlap by link: 0", trace)
