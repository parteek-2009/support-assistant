import json
import unittest
from collections import Counter
from pathlib import Path


def rows(path):
    return [json.loads(line) for line in Path(path).read_text("utf-8-sig").splitlines()]


class Corrections(unittest.TestCase):
    def test_operator_rolls_back_after_post_write_drift_and_allows_a_clean_retry(self):
        import sqlite3
        from contextlib import closing
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from server.card_corrections import (
            apply_promise_flags, backup_originals, backup_promises, fingerprint, inventory,
            reviewed_cards,
        )

        # SQLite supplies a real, isolated transaction. Adapt the PostgreSQL lock,
        # vector projection and parameter syntax, and run the actual flag UPDATE.
        class LocalCards:
            def transaction(self):
                return db

            def execute(self, sql, params=()):
                if sql.startswith("LOCK TABLE"):
                    return db.execute("BEGIN IMMEDIATE")
                if sql.strip().startswith("SELECT"):
                    cursor = db.execute("SELECT * FROM cards ORDER BY id")
                    cursor.row_factory = lambda _, row: (*row[:5], bool(row[5]), *row[6:])
                    return cursor
                return db.execute(sql.replace("public.cards", "cards").replace("%s", "?"), params)

        before, cards = reviewed_cards()
        initial = [dict(c, embedding="[1,0]", embedding_model="local", search_terms="words",
                        search_ok=1) for c in before]
        with closing(sqlite3.connect(":memory:")) as db, TemporaryDirectory() as folder:
            db.execute("""CREATE TABLE cards (id TEXT PRIMARY KEY, kind, source, date, text,
                       promise, embedding, model, terms, ok)""")
            db.executemany("""INSERT INTO cards VALUES (:id, :kind, :source, :date, :text,
                           :promise, '[1,0]', 'local', 'words', 1)""", cards)
            db.commit()
            local = LocalCards()
            original = inventory(local)
            with patch.multiple("server.card_corrections", ORIGINAL=fingerprint(initial),
                                V1_03A=fingerprint(original), BACKUP=Path(folder) / "legacy.json",
                                PROMISE_BACKUP=Path(folder) / "flags" / "ten.json"):
                with self.assertRaisesRegex(ValueError, "backup"):
                    apply_promise_flags(local)
                backup_promises(original)
                with self.assertRaisesRegex(ValueError, "backup"):
                    apply_promise_flags(local)
                self.assertEqual(inventory(local), original)
                backup_originals(initial)
                db.execute("""CREATE TRIGGER drift AFTER UPDATE OF promise ON cards
                           BEGIN UPDATE cards SET embedding='drift' WHERE id=NEW.id; END""")
                with self.assertRaisesRegex(ValueError, "outside the ten"):
                    apply_promise_flags(local)
                self.assertEqual(inventory(local), original)
                db.execute("DROP TRIGGER drift")
                self.assertTrue(apply_promise_flags(local))
                expected = [dict(r, promise=False) if r["kind"] == "conversation" else r
                            for r in original]
                self.assertEqual(inventory(local), expected)
                self.assertFalse(apply_promise_flags(local))
                self.assertEqual(inventory(local), expected)

    def test_inventory_gate_requires_the_ten_flag_backup_on_final_rows(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from server.card_corrections import reviewed_cards
        from tests.check_card_corrections import check

        _, cards = reviewed_cards()
        rows = [dict(c, search_ok=True, promise=False) if c["kind"] == "conversation"
                else dict(c, search_ok=True) for c in cards]
        with TemporaryDirectory() as folder, patch("server.card_corrections.PROMISE_BACKUP",
                                                   Path(folder) / "missing.json"):
            with self.assertRaisesRegex(ValueError, "backup"):
                check(rows)

    def test_dry_run_is_a_no_op_only_after_verified_completion(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from server.card_corrections import backup_promises, fingerprint, reviewed_cards
        from tests.check_card_corrections import dry_run

        _, cards = reviewed_cards()
        rows = [dict(c, search_ok=True) for c in cards]
        with TemporaryDirectory() as folder, patch("server.card_corrections.PROMISE_BACKUP",
                                                   Path(folder) / "ten.json"), patch(
                "server.card_corrections.V1_03A", fingerprint(rows)):
            backup_promises(rows)
            completed = [dict(r, promise=False) if r["kind"] == "conversation" else r for r in rows]
            self.assertEqual(dry_run(completed), [])
            with self.assertRaises(ValueError):
                backup_promises(completed)
            completed[0]["text"] += " Extra"
            with self.assertRaises(ValueError):
                dry_run(completed)

    def test_promise_backup_recovers_the_174_rows_without_losing_vectors(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from server.card_corrections import (
            backup_promises, fingerprint, reviewed_cards, verify_promise_result,
        )

        _, cards = reviewed_cards()
        original = [dict(c, search_ok=True, embedding="[1,0]", search_terms="words") for c in cards]
        final = [dict(r, promise=False) if r["kind"] == "conversation" else r for r in original]
        with TemporaryDirectory() as folder, patch("server.card_corrections.V1_03A",
                                                    fingerprint(original)):
            path = Path(folder) / "ten.json"
            with patch("server.card_corrections.PROMISE_BACKUP", path):
                with self.assertRaisesRegex(ValueError, "backup"):
                    verify_promise_result(final)
                backup_promises(original)
                saved = json.loads(path.read_text("utf-8"))
                self.assertEqual(saved, [r for r in original
                                         if r["kind"] == "conversation" and r["promise"]])
                self.assertEqual(verify_promise_result(final), original)
                for field in ("embedding", "search_terms"):
                    dirty = [dict(r, **{field: "drift"}) if r["id"] == "C-0058.2" else r
                             for r in final]
                    with self.assertRaises(ValueError):
                        verify_promise_result(dirty)
                saved[0]["embedding"] = "[0,1]"
                path.write_text(json.dumps(saved), "utf-8")
                with self.assertRaises(ValueError):
                    verify_promise_result(final)

    def test_dry_run_reports_only_flag_changes_and_checks_isolation(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from server.card_corrections import fingerprint, reviewed_cards
        from tests.check_card_corrections import dry_run

        _, cards = reviewed_cards()
        rows = [dict(c, search_ok=True, embedding="[1,0]") for c in cards]
        original = [r.copy() for r in rows]
        with patch("server.card_corrections.V1_03A", fingerprint(rows)):
            with redirect_stdout(StringIO()) as report:
                planned = dry_run(rows)
        print(report.getvalue(), end="")
        self.assertEqual(len(planned), 10)
        self.assertEqual(rows, original)
        self.assertIn("Overlap by ID: 0", report.getvalue())
        self.assertIn("Overlap by link: 0", report.getvalue())
        self.assertIn("10 promise flags", report.getvalue())

    def test_dry_run_rejects_drift_in_174_even_when_all_text_is_correct(self):
        from tests.check_card_corrections import dry_run
        from server.card_corrections import reviewed_cards

        _, cards = reviewed_cards()
        drifted = [dict(c, embedding="[0,1]", search_ok=True) for c in cards]
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            dry_run(drifted)

    def test_promise_preview_accepts_a_complete_retry_and_refuses_partial_or_wrong_rows(self):
        from server.card_corrections import promise_changes, reviewed_cards

        _, cards = reviewed_cards()
        rows = [dict(card, search_ok=True) for card in cards]
        targets = promise_changes(rows)
        targets[0]["promise"] = False
        with self.assertRaisesRegex(ValueError, "inventory"):
            promise_changes(rows)
        for row in targets:
            row["promise"] = False
        self.assertEqual(promise_changes(rows), [])
        for change in ({"source": "exports/wrong"}, {"text": "Unapproved cut"},
                       {"promise": None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                promise_changes([dict(r, **change) if r is targets[1] else r for r in rows])
        with self.assertRaisesRegex(ValueError, "inventory"):
            promise_changes([dict(r, promise=False) for r in rows])

    def test_promise_preview_selects_exactly_the_ten_reviewed_edits(self):
        from server.card_corrections import promise_changes, reviewed_cards

        _, cards = reviewed_cards()
        current = [dict(card, search_ok=True) for card in cards]
        original = [row.copy() for row in current]
        targets = promise_changes(current)
        self.assertEqual({row["id"] for row in targets}, {
            "C-0008", "C-0021", "C-0043", "C-0058", "C-0058.2", "C-0111",
            "C-0160", "C-0222.2", "C-0223", "C-0254",
        })
        self.assertEqual(len(targets), 10)
        self.assertTrue(all(row["promise"] is True and row["kind"] == "conversation"
                            for row in targets))
        self.assertEqual({row["id"] for row in current if row["promise"] and row not in targets},
                         {"doc-account-and-data-1", "doc-getting-started-3"})
        self.assertEqual(current, original)

    def test_signed_off_decisions(self):
        approved = Path("kb/card-corrections.jsonl")
        self.assertTrue(approved.is_file(), "Missing reviewed decisions")
        decisions = rows(approved)
        self.assertEqual(Counter(d["decision"] for d in decisions),
                         {"keep": 38, "edit": 19, "exclude": 7})
        self.assertEqual(len({(d["source"], d["id"]) for d in decisions}), 64)
        self.assertEqual(sum(len(d.get("remove", [])) for d in decisions), 20)
        self.assertEqual({d["id"] for d in decisions if d["decision"] == "exclude"},
                         {"C-0076", "C-0082", "doc-faq-4", "doc-getting-started-1",
                          "C-0116", "C-0122", "C-0212"})

    def test_only_the_approved_promise_disappears(self):
        from server.card_corrections import corrected_cards

        card = dict(id="C-0099", source="exports/a", kind="conversation",
                    text="Will it work?\n\nOnly if enabled. I'll check. Never disable it.")
        edit = dict(id=card["id"], source=card["source"], decision="edit",
                    remove=["I'll check."])
        self.assertEqual(corrected_cards([card], [edit]), [
            dict(card, text="Will it work?\n\nOnly if enabled. Never disable it.")])
        self.assertIn("I'll check.", card["text"])

    def test_selects_one_issue_on_a_shared_link(self):
        from server.card_corrections import corrected_cards

        first = dict(id="C-0099", source="exports/a")
        other = dict(first, id="C-0099.2")
        decisions = [dict(first, decision="keep"), dict(other, decision="exclude")]
        self.assertEqual(corrected_cards([first, other], decisions), [first])

    def test_refuses_missing_ambiguous_or_misdirected_decisions(self):
        from server.card_corrections import corrected_cards

        card = dict(id="C-0099", source="exports/a")
        exclusion = dict(card, decision="exclude")
        for changes in ([dict(exclusion, source="exports/z")], [exclusion, exclusion],
                        [dict(exclusion, decision="rewrite")]):
            with self.assertRaisesRegex(ValueError, "decision"):
                corrected_cards([card], changes)

    def test_refuses_ambiguous_cuts_and_empty_answers(self):
        from server.card_corrections import corrected_cards

        card = dict(id="C-0099", source="exports/a", text="Question?\n\nA. No. No.")
        for cuts in ([], ["No."], ["Question?"], ["A. No. No."], ["A.", "A."], [""]):
            with self.subTest(cuts=cuts), self.assertRaisesRegex(ValueError, "cut"):
                corrected_cards([card], [dict(card, decision="edit", remove=cuts)])

    def test_offline_faq_conflict_kept_out_of_search(self):
        from server.card_corrections import reviewed_cards
        from server.evidence import facts

        before, after = reviewed_cards()
        self.assertEqual(len(before), 181)
        self.assertEqual(Counter(c["kind"] for c in after), {"conversation": 128, "doc": 46})
        faq = next(c for c in before if c["id"] == "doc-faq-4")
        self.assertIn("Starter includes 3 seats", faq["text"])
        confirmed = facts(Path("kb/facts.md").read_text("utf-8-sig").splitlines())
        self.assertTrue(any("| plan.starter.seats | 2 seats included |" in f for f in confirmed))
        self.assertFalse(any(c["id"] == faq["id"] or c["source"] == faq["source"] for c in after))

    def test_unexpected_wording_cannot_be_authorised_by_the_manifest(self):
        from tempfile import TemporaryDirectory
        from server.card_corrections import reviewed_cards

        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("cards.jsonl", "card-corrections.jsonl", "facts.md"):
                data = Path("kb", name).read_bytes()
                if name == "card-corrections.jsonl":
                    data = data.replace(b", so you're full", b"so you're full")
                (root / name).write_bytes(data)
            with self.assertRaisesRegex(ValueError, "reviewed"):
                reviewed_cards(root)

    def test_live_inventory_must_match_the_reviewed_rows(self):
        from server.card_corrections import verify_inventory

        card = dict(id="C-0099", kind="conversation", source="exports/a",
                    text="Q\n\nOnly if enabled.", date=None, promise=False)
        row = dict(card, search_ok=True)
        verify_inventory([row], [card])
        for actual in ([], [row, row], [dict(row, text="Changed.")],
                       [dict(row, source="exports/z")], [dict(row, promise=True)],
                       [dict(row, search_ok=False)]):
            with self.assertRaisesRegex(ValueError, "inventory"):
                verify_inventory(actual, [card])

    def test_isolation_rejects_a_planted_heldout_source_in_preview(self):
        from server.card_corrections import check_sources
        from server.isolation import _identities, _show

        held = Path("docs/v0/heldout-ids.txt").read_text("utf-8-sig").splitlines()
        reference = dict(_identities(Path("environment/conversations.jsonl")))
        samples = [(uid, reference[uid]) for uid in held[:2]]
        _show("Negative test links", samples)
        planted = [dict(id=uid, kind="conversation", source=link) for uid, link in samples]
        with self.assertRaisesRegex(ValueError, "Held-out overlap"):
            check_sources(planted)

    def test_preview_and_gate_require_read_only_mode(self):
        from tests.check_card_corrections import read_inventory

        class Writable:
            def execute(self, sql):
                if sql != "SHOW transaction_read_only":
                    raise AssertionError("Tried to read the cards without checking the transaction")
                return self

            def fetchone(self):
                return ("off",)

        with self.assertRaisesRegex(ValueError, "read-only"):
            read_inventory(Writable())

    def test_read_only_inventory_returns_original_columns_and_search_proof(self):
        from tests.check_card_corrections import read_inventory

        class ReadOnly:
            def execute(self, sql, params=()):
                if not sql.strip().startswith(("SHOW", "SELECT")):
                    raise AssertionError("Unexpected write")
                return self

            def fetchone(self):
                return ("on",)

            def fetchall(self):
                return [("doc-help-1", "doc", "environment/docs/help.md#Help",
                         None, "Help", False, "[0,1]", "model", "'help':1", True)]

        row, = read_inventory(ReadOnly())
        self.assertEqual(row["embedding"], "[0,1]")
        self.assertTrue(row["search_ok"])
        self.assertEqual(row["text"], "Help")

    def test_dry_run_proposes_19_edits_and_seven_exclusions_without_mutating_input(self):
        from server.card_corrections import reviewed_cards, preview

        before, _ = reviewed_cards()
        current = [dict(c, search_ok=True) for c in before]
        original = [c.copy() for c in current]
        proposed = preview(current)
        self.assertEqual(current, original)
        self.assertEqual(len(proposed), 174)
        self.assertEqual(sum(c in before for c in proposed), 155)
        self.assertEqual(len(proposed) - 155, 19)
        self.assertEqual(len(current) - len(proposed), 7)

    def test_repeat_run_is_a_no_op_and_partial_changes_stop(self):
        from server.card_corrections import reviewed_cards, preview

        _, after = reviewed_cards()
        completed = [dict(c, search_ok=True) for c in after]
        self.assertEqual(preview(completed), after)
        completed[0]["text"] += " Unexpected."
        with self.assertRaisesRegex(ValueError, "inventory"):
            preview(completed)

    def test_final_gate_cannot_pass_on_the_original_database(self):
        from tests.check_card_corrections import check
        from server.card_corrections import reviewed_cards

        before, _ = reviewed_cards()
        with self.assertRaisesRegex(ValueError, "174"):
            check([dict(c, search_ok=True) for c in before])

    def test_dry_run_distinguishes_excluded_and_edited_issues(self):
        from server.card_corrections import changes, preview, reviewed_cards

        before, _ = reviewed_cards()
        rows = [dict(c, search_ok=True) for c in before]
        edits, exclusions = changes(rows, preview(rows))
        self.assertEqual(len(edits), 19)
        self.assertEqual(len(exclusions), 7)
        answer = next(c["text"] for c in edits if c["id"] == "C-0254")
        self.assertNotIn("you won't lose any leads.", answer)
        self.assertNotIn("which is what happened with your new laptop", answer)
        self.assertIn("it doesn't start by itself.", answer)

    def test_final_gate_rejects_a_wrong_card_even_if_count_is_correct(self):
        from tests.check_card_corrections import check
        from server.card_corrections import reviewed_cards

        _, after = reviewed_cards()
        wrong = [dict(c, search_ok=True) for c in after]
        wrong[0]["source"] = "exports/other"
        with self.assertRaisesRegex(ValueError, "inventory"):
            check(wrong)

    def test_inventory_fingerprint_detects_an_unexpected_vector_change(self):
        from server.card_corrections import fingerprint

        first = dict(id="C-0010", source="exports/a", embedding="[1,0]")
        second = dict(id="C-0020", source="exports/b", embedding="[0,1]")
        expected = fingerprint([first, second])
        self.assertEqual(fingerprint([second, first]), expected)
        self.assertNotEqual(fingerprint([first, dict(second, embedding="[1,0]")]), expected)

    def test_only_edits_get_local_vectors_and_all_must_be_complete(self):
        from server.card_corrections import embed_edits

        class LocalModel:
            def passage_embed(self, texts):
                for text in texts:
                    yield [1.0] * (384 if text == "new" else 383)

        card = dict(id="C-0099", source="exports/a", text="new")
        vectors = embed_edits([card], LocalModel())
        self.assertEqual(len(vectors[("exports/a", "C-0099")]), 384)
        with self.assertRaisesRegex(ValueError, "vector"):
            embed_edits([dict(card, text="incomplete")], LocalModel())

    def test_restore_proof_includes_original_vectors_and_protects_kept_rows(self):
        from server.card_corrections import fingerprint, verify_restoration

        keep = dict(id="C-0090", source="exports/a", embedding="[1,0]")
        old = dict(id="C-0099", source="exports/b", embedding="[0,1]")
        excluded = dict(id="C-0099.2", source="exports/b", embedding="[1,0]")
        original = [keep, old, excluded]
        now = [keep, dict(old, embedding="[1,0]")]
        proof = fingerprint(original)
        verify_restoration(now, [old, excluded], proof)
        for damaged, backup in ((now, [old]), (now, [now[1], excluded]),
                                ([dict(keep, embedding="[0,1]"), now[1]], [old, excluded])):
            with self.assertRaisesRegex(ValueError, "restore"):
                verify_restoration(damaged, backup, proof)

    def test_a_stale_embedding_cannot_pass_for_an_edited_card(self):
        from server.card_corrections import verify_vectors

        card = dict(id="C-0099", source="exports/a", embedding="[0.1,0.9]")
        vectors = {("exports/a", "C-0099"): [0.10000000149011612, 0.8999999761581421]}
        verify_vectors([card], vectors)
        with self.assertRaisesRegex(ValueError, "vector"):
            verify_vectors([dict(card, embedding="[0.9,0.1]")], vectors)

    def test_gate_requires_original_backup_in_addition_to_matching_content(self):
        from tests.check_card_corrections import check
        from server.card_corrections import reviewed_cards

        _, after = reviewed_cards()
        with self.assertRaisesRegex(ValueError, "backup"):
            check([dict(c, search_ok=True) for c in after], backup=[])

    def test_gate_refuses_the_wrong_26_originals(self):
        from tests.check_card_corrections import check
        from server.card_corrections import reviewed_cards

        before, after = reviewed_cards()
        with self.assertRaisesRegex(ValueError, "inventory"):
            check([dict(c, search_ok=True) for c in after],
                  backup=[dict(c, search_ok=True) for c in before[:26]])

    def test_gate_refuses_drift_in_original_vectors(self):
        from tests.check_card_corrections import check
        from server.card_corrections import reviewed_cards, identity, changes

        before, after = reviewed_cards()
        edits, excluded = changes(before, after)
        affected = {identity(c) for c in edits + excluded}
        bad = [dict(c, search_ok=True, embedding="[]") for c in before if identity(c) in affected]
        with self.assertRaisesRegex(ValueError, "restore"):
            check([dict(c, search_ok=True) for c in after], backup=bad)

    def test_dry_run_stops_if_a_live_vector_drifted(self):
        from server.card_corrections import reviewed_cards
        from tests.check_card_corrections import dry_run

        before, _ = reviewed_cards()
        drifted = [dict(c, embedding="[0,1]", search_ok=True) for c in before]
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            dry_run(drifted)

    def test_backup_round_trips_vectors_and_never_overwrites_another_snapshot(self):
        from tempfile import TemporaryDirectory
        from server.card_corrections import save_backup

        original = [dict(id="C-0001", source="exports/a", embedding="[0.125,-0.875]")]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "originals.json"
            self.assertEqual(save_backup(path, original), original)
            self.assertEqual(json.loads(path.read_text("utf-8")), original)
            self.assertEqual(save_backup(path, original), original)
            with self.assertRaisesRegex(ValueError, "backup"):
                save_backup(path, [dict(original[0], embedding="[0,1]")])
            self.assertEqual(json.loads(path.read_text("utf-8")), original)

    def test_backup_and_apply_refuse_an_unreviewed_starting_state(self):
        from server.card_corrections import backup_originals

        with self.assertRaisesRegex(ValueError, "fingerprint"):
            backup_originals([])

    def test_no_backup_in_repository(self):
        from server.card_corrections import save_backup

        with self.assertRaisesRegex(ValueError, "outside"):
            save_backup(Path("kb"), [])

    def test_apply_aborts_the_transaction_on_unexpected_inventory(self):
        from unittest.mock import MagicMock
        from server.card_corrections import apply_corrections

        db = MagicMock()
        db.execute.return_value.fetchall.return_value = []
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            apply_corrections(db)
        self.assertIs(db.transaction.return_value.__exit__.call_args.args[0], ValueError)
        self.assertTrue(all(call.args[0].strip().startswith(("LOCK", "SELECT"))
                            for call in db.execute.call_args_list))

    def test_repeat_apply_rejects_an_unverified_174_card_state(self):
        from unittest.mock import MagicMock
        from server.card_corrections import apply_corrections

        db = MagicMock()
        db.execute.return_value.fetchall.return_value = [
            ("C-0001", "conversation", "exports/a", None, "wrong", False,
             "[0,1]", "model", "wrong", False)
        ] * 174
        with self.assertRaisesRegex(ValueError, "inventory identities"):
            apply_corrections(db)
        self.assertTrue(all(call.args[0].strip().startswith(("LOCK", "SELECT"))
                            for call in db.execute.call_args_list))

    def test_excluded_or_missing_cards_fail_either_search_path(self):
        from unittest.mock import MagicMock
        from tests.check_card_corrections import verify_search

        cards = [dict(source="exports/a", id="C-0001", embedding="[1,0]"),
                 dict(source="exports/b", id="C-0002", embedding="[0,1]")]
        clean = [("C-0001", "exports/a", -1.0), ("C-0002", "exports/b", 0.0)]
        wrong = [clean[0], ("doc-faq-4", "environment/docs/faq.md#FAQ", 1.0)]
        db = MagicMock()
        for result in ([wrong, clean], [clean, wrong], [clean, clean[:1]]):
            db.execute.return_value.fetchall.side_effect = result
            with self.assertRaisesRegex(ValueError, "search"):
                verify_search(db, cards)

    def test_search_proof_does_not_print_unvalidated_doc_headings(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import MagicMock
        from tests.check_card_corrections import verify_search

        db = MagicMock()
        source = "environment/docs/faq.md#Unverified heading"
        db.execute.return_value.fetchall.return_value = [("doc-faq-1", source, 1.0)]
        with redirect_stdout(StringIO()) as report:
            verify_search(db, [dict(id="doc-faq-1", source=source, embedding="[1,0]")])
        self.assertNotIn("Unverified heading", report.getvalue())
