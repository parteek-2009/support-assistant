"""Offline operator tools for the reviewed V1-03A and V1-03D corrections.

Use python -m tests.check_card_corrections --dry-run for V1-03D. Save the ten
rows with backup_promises() from a read-only inventory. Only the authorized
operator calls apply_promise_flags() on a fresh connection after recovery tests.
"""

import hashlib
import json
import math
import os
from array import array
from pathlib import Path

from server.isolation import _show, audit_cards

KB = Path(__file__).resolve().parents[1] / "kb"
BACKUP = Path.home() / "Documents/Vesper-PR-backups/V1-03A/original-rows.json"
PROMISE_BACKUP = BACKUP.parent.parent / "V1-03D" / "promise-rows.json"
# Read-only preview of the 181 Neon rows, including search fields and vectors.
ORIGINAL = "827c4a92452fe135ed5340d93768218b41c6acb6467ec9fef0bf899511d71a81"
# Read-only V1-03A inventory after verification of all 174 rows, vectors and search terms.
V1_03A = "fa2695c0f745539ddbe9a1336b9cd4185eab241df8b0c4923caae9d518cb6711"


def identity(card):
    return card["source"], card["id"]


def corrected_cards(cards, decisions):
    actions = {identity(d): d for d in decisions}
    matches = [(c["id"], c["id"], c["source"]) for c in cards if identity(c) in actions]
    _show("Decisions matched by source and card", matches)
    if (len(actions) != len(decisions) or len(matches) != len(decisions)
            or len({c["id"] for c in cards}) != len(cards)
            or any(d["decision"] not in ("edit", "keep", "exclude") for d in decisions)):
        raise ValueError("Duplicate, missing or invalid decision or card")
    result = []
    for card in cards:
        decision = actions.get(identity(card))
        if decision and decision["decision"] == "exclude":
            continue
        if decision and decision["decision"] == "edit":
            question, _, answer = card["text"].partition("\n\n")
            if not decision.get("remove"):
                raise ValueError("Missing approved cut")
            for cut in decision["remove"]:
                if not cut or answer.count(cut) != 1:
                    raise ValueError("Expected each approved cut exactly once")
                left, _, right = answer.partition(cut)
                if left.endswith(" ") and right.startswith(" "):
                    right = right[1:]
                answer = (left + right).strip()
            if not answer:
                raise ValueError("Approved cut leaves no answer")
            card = dict(card, text=question + "\n\n" + answer)
        result.append(card)
    return result


def reviewed_cards(folder=KB):
    # Pin the signed-off inputs independent of Git's Windows line ending conversion.
    def checked(name, digest):
        data = (folder / name).read_text("utf-8-sig")
        if hashlib.sha256(data.encode()).hexdigest() != digest:
            raise ValueError(f"{name} differs from the reviewed version")
        return data.splitlines()

    checked("facts.md", "2df28495b9155a760b354b5e0c930c31ec50d1ac5007c07dfdc96b092ac46242")
    cards = checked("cards.jsonl", "7f2574e7d9a2b1daaeb5c8d47b7088c94e5ae8866459d54b81fc6c5f82c49809")
    decisions = checked("card-corrections.jsonl",
                        "addcd5e8649efc130671315450583d1ce4515f3dc484e1a77853c79a81a9cd8f")
    before = list(map(json.loads, cards))
    return before, corrected_cards(before, list(map(json.loads, decisions)))


def verify_inventory(rows, expected):
    actual = {identity(r): r for r in rows}
    matches = [(c["id"], c["id"], c["source"]) for c in expected if identity(c) in actual]
    _show("Inventory matched by source and card", matches)
    if len(actual) != len(rows) or len(rows) != len(expected) or len(matches) != len(expected):
        raise ValueError("Unexpected inventory identities")
    for card in expected:
        row = actual[identity(card)]
        if not row["search_ok"] or any(row[k] != v for k, v in card.items()):
            raise ValueError(f"Unexpected inventory data for {card['id']}")


def check_sources(cards):
    audit_cards([(c["id"], c["kind"], c["source"]) for c in cards])


def inventory(db):
    from server.embeddings import MODEL

    columns = ("id", "kind", "source", "date", "text", "promise", "embedding",
               "embedding_model", "search_terms", "search_ok")
    data = db.execute("""
        SELECT id, kind, source, date::text, text, promise, embedding::text,
               embedding_model, search_terms::text,
               embedding_model = %s AND vector_dims(embedding) = 384
               AND vector_norm(embedding) > 0
               AND search_terms = to_tsvector('english'::regconfig, text)
        FROM public.cards ORDER BY id
    """, (MODEL,)).fetchall()
    return [dict(zip(columns, row, strict=True)) for row in data]


def preview(rows):
    before, after = reviewed_cards()
    verify_inventory(rows, after if len(rows) == len(after) else before)
    check_sources(after)
    return after


def changes(rows, proposed):
    target = {identity(c): c for c in proposed}
    edits, exclusions, matched = [], [], []
    for row in rows:
        card = target.get(identity(row))
        if card is None:
            exclusions.append(row)
            continue
        matched.append((row["id"], card["id"], card["source"]))
        if card["text"] != row["text"]:
            edits.append(card)
    _show("Retained cards matched", matched)
    if len(matched) != len(proposed):
        raise ValueError("Missing card in original inventory")
    return edits, exclusions


def promise_changes(rows):
    """Select only flagged conversation edits reproduced from the pinned V1-03A cuts."""
    before, after = reviewed_cards()
    edits, _ = changes(before, after)
    approved = {identity(c) for c in edits if c["kind"] == "conversation" and c["promise"]}
    targets = [r for r in rows if identity(r) in approved]
    _show("Reviewed promise cuts matched", [(r["id"], r["id"], r["source"]) for r in targets])
    if len(targets) != 10:
        raise ValueError("Expected ten reviewed promise cuts")
    complete = all(r["promise"] is False for r in targets)
    if complete:
        after = [dict(c, promise=False) if identity(c) in approved else c for c in after]
    verify_inventory(rows, after)
    return [] if complete else targets


def preview_promises(rows):
    if not any(r["kind"] == "conversation" and r["promise"] for r in rows):
        verify_promise_result(rows)
        check_sources(rows)
        return []
    if fingerprint(rows) != V1_03A:
        raise ValueError("Inventory fingerprint differs from V1-03A")
    targets = promise_changes(rows)
    check_sources(rows)
    return targets


def fingerprint(rows):
    data = json.dumps(sorted(rows, key=identity), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def embed_edits(edits, model):
    vectors = {}
    for card, vector in zip(edits, model.passage_embed([c["text"] for c in edits]), strict=True):
        values = list(map(float, vector))
        if len(values) != 384 or not all(map(math.isfinite, values)) or not any(values):
            raise ValueError("Invalid local vector")
        vectors[identity(card)] = values
    return vectors


def verify_restoration(rows, backup, expected=None):
    restored = {identity(c): c for c in rows}
    _show("Backed-up edits matched", [(c["id"], c["id"], c["source"]) for c in backup
                                      if identity(c) in restored])
    restored.update((identity(c), c) for c in backup)
    if fingerprint(restored.values()) != (ORIGINAL if expected is None else expected):
        raise ValueError("Cannot restore the original inventory and vectors")


def verify_vectors(rows, vectors):
    # pgvector serializes single precision values as shortest round-trip decimals.
    edited = [r for r in rows if identity(r) in vectors]
    _show("Edited vector matches", [(r["id"], r["id"], r["source"]) for r in edited])
    if len(edited) != len(vectors):
        raise ValueError("Missing edited vector")
    for row in edited:
        stored = array("f", json.loads(row["embedding"]))
        if stored != array("f", vectors[identity(row)]):
            raise ValueError(f"Unexpected vector for {row['id']}")


def save_backup(path, originals):
    if path.resolve().is_relative_to(KB.parent) or path.is_symlink():
        raise ValueError("Use a regular backup file outside the repository")
    try:
        with path.open("x", encoding="utf-8") as out:
            json.dump(originals, out)
            out.flush()
            os.fsync(out.fileno())
    except FileExistsError:
        pass
    saved = json.loads(path.read_text("utf-8"))
    if saved != originals:
        raise ValueError("Existing backup differs from original rows")
    return saved


def backup_originals(rows):
    if fingerprint(rows) != ORIGINAL:
        raise ValueError("Inventory fingerprint differs from the reviewed Neon snapshot")
    check_sources(rows)
    edits, removed = changes(rows, preview(rows))
    affected = {identity(c) for c in edits + removed}
    originals = [c for c in rows if identity(c) in affected]
    _show("Affected rows", [(c["id"], c["id"], c["source"]) for c in originals])
    saved = save_backup(BACKUP, originals)
    verify_restoration([c for c in rows if identity(c) not in affected], saved)
    return saved


def apply_corrections(db):
    """One operator-only transaction. The read-only inventory gate never calls this."""
    with db.transaction():
        db.execute("LOCK TABLE public.cards IN SHARE ROW EXCLUSIVE MODE NOWAIT")
        rows = inventory(db)
        if len(rows) == 174:
            verify_corrected(rows)
            return False
        if fingerprint(rows) != ORIGINAL:
            raise ValueError("Inventory fingerprint differs from the reviewed Neon snapshot")

        before, after = reviewed_cards()
        edits, removed = changes(before, after)
        saved = verified_backup(before, edits, removed)
        verify_restoration(rows, saved)

        from server.embeddings import load_model

        vectors = embed_edits(edits, load_model())
        updates = [dict(source=c["source"], id=c["id"], text=c["text"],
                        embedding=json.dumps(vectors[identity(c)])) for c in edits]
        drops = [dict(source=c["source"], id=c["id"]) for c in removed]
        # One statement for the disjoint sets. PostgreSQL regenerates search_terms.
        check_sources(after)
        counts = db.execute("""
            WITH edited AS (
                UPDATE public.cards AS c SET text = e.text, embedding = e.embedding::vector
                FROM jsonb_to_recordset(%s::jsonb)
                     AS e(source text, id text, text text, embedding text)
                WHERE c.source = e.source AND c.id = e.id
                RETURNING c.id
            ), excluded AS (
                DELETE FROM public.cards AS c
                USING jsonb_to_recordset(%s::jsonb) AS d(source text, id text)
                WHERE c.source = d.source AND c.id = d.id
                RETURNING c.id
            )
            SELECT (SELECT count(*) FROM edited), (SELECT count(*) FROM excluded)
        """, (json.dumps(updates), json.dumps(drops))).fetchone()
        if counts != (19, 7):
            raise ValueError("Unexpected number of changed cards")
        result = inventory(db)
        verify_inventory(result, after)
        verify_restoration(result, saved)
        verify_vectors(result, vectors)
    return True


def read_backup(path):
    if not path.is_file() or path.is_symlink() or path.resolve().is_relative_to(KB.parent):
        raise ValueError("Missing or unsafe original row backup")
    return json.loads(path.read_text("utf-8"))


def backup_promises(rows):
    targets = preview_promises(rows)
    if not targets:
        raise ValueError("Cannot back up already corrected flags as originals")
    PROMISE_BACKUP.parent.mkdir(parents=True, exist_ok=True)
    save_backup(PROMISE_BACKUP, targets)
    keys = {identity(r) for r in targets}
    proposed = [dict(r, promise=False) if identity(r) in keys else r for r in rows]
    verify_promise_result(proposed)


def verify_promise_result(rows):
    """Prove the ten flag changes in both directions, including the saved vectors."""
    if promise_changes(rows):
        raise ValueError("Conversation promise flags still pending")
    saved = read_backup(PROMISE_BACKUP)
    if len(saved) != 10:
        raise ValueError("Expected a ten-row promise backup")
    verify_restoration(rows, saved, V1_03A)
    # Restoring whole rows alone could hide a changed vector on an affected card.
    keys = {identity(r) for r in saved}
    original = [dict(r, promise=True) if identity(r) in keys else r for r in rows]
    if fingerprint(original) != V1_03A:
        raise ValueError("Unexpected changes outside the ten promise flags")
    return original


def apply_promise_flags(db):
    """Operator only. Refuse any starting state except the two verified inventories."""
    with db.transaction():
        db.execute("LOCK TABLE public.cards IN SHARE ROW EXCLUSIVE MODE NOWAIT")
        rows = inventory(db)
        targets = preview_promises(rows)
        if not targets:
            return False
        verify_inventory(read_backup(PROMISE_BACKUP), targets)
        verify_original_recovery(rows, *reviewed_cards())
        pairs = ", ".join(["(%s, %s)"] * len(targets))
        params = [value for row in targets for value in identity(row)]
        changed = db.execute(f"""
            UPDATE public.cards SET promise = FALSE
            WHERE kind = 'conversation' AND promise IS TRUE
              AND (source, id) IN ({pairs})
            RETURNING source, id
        """, params).fetchall()
        if len(changed) != len(targets) or set(changed) != {identity(r) for r in targets}:
            raise ValueError("Unexpected promise updates")
        _show("Updated promise matches", [(uid, uid, src) for src, uid in changed])
        verify_promise_result(inventory(db))
    return True


def verified_backup(before, edits, removed, backup=None):
    if backup is None:
        backup = read_backup(BACKUP)
    if len(backup) != 26:
        raise ValueError("Expected a 26-row backup")
    affected = {identity(c) for c in edits + removed}
    verify_inventory(backup, [c for c in before if identity(c) in affected])
    return backup


def verify_original_recovery(rows, before, after, backup=None):
    edits, removed = changes(before, after)
    saved = verified_backup(before, edits, removed, backup)
    verify_restoration(rows, saved)
    return edits


def verify_corrected(rows, backup=None):
    from server.embeddings import load_model

    if len(rows) != 174:
        raise ValueError("Expected 174 corrected cards")
    before, after = reviewed_cards()
    verify_inventory(rows, after)
    check_sources(after)
    edits = verify_original_recovery(rows, before, after, backup)
    verify_vectors(rows, embed_edits(edits, load_model()))
