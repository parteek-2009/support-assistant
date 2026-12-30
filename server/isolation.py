"""Run before storing cards. Keep the ID/link trace local."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path


def _identities(path):
    # Project only the two top-level fields. Never decode whole conversations.
    with closing(sqlite3.connect(":memory:")) as db, path.open(encoding="utf-8-sig") as rows:
        for row in rows:
            yield db.execute(
                "SELECT json_extract(?1, '$.id'), json_extract(?1, '$.link')", (row,)
            ).fetchone()


def audit_cards(cards):
    """Every ingest must call this with its proposed (id, kind, source) rows before writing."""
    root = Path(__file__).resolve().parents[1]
    v0 = root / "docs/v0"
    check_isolation(
        cards,
        (v0 / "heldout-ids.txt").read_text(encoding="utf-8-sig").splitlines(),
        _identities(root / "environment/conversations.jsonl"),
        _identities(v0 / "ingest-set.jsonl"),
    )


def _show(label, matches):
    print(f"{label}: {len(matches)}")
    for match in matches[:2]:
        print(*match)


def _mapping(rows):
    result = {}
    links = set()
    for uid, link in rows:
        if (not re.fullmatch(r"C-[0-9]{4}", uid or "")
                or not re.fullmatch(r"exports/\S+", link or "")
                or uid in result or link in links):
            raise ValueError("Missing or ambiguous conversation mapping")
        result[uid] = link
        links.add(link)
    return result


def check_isolation(cards, heldout_ids, reference, eligible):
    """Cards are (id, kind, source). Each export supplies its own (id, link) pairs."""
    if len(heldout_ids) != 50 or len(set(heldout_ids)) != 50:
        raise ValueError("Expected 50 unique held-out IDs")
    reference = _mapping(reference)
    held = {uid: reference[uid] for uid in heldout_ids if uid in reference}
    _show("Held-out IDs matched", list(held.items()))
    if len(held) != 50:
        raise ValueError("Incomplete held-out mapping")

    cards = list(cards)
    if not cards:
        raise ValueError("Empty card inventory")
    conversations = []
    for uid, kind, source in cards:
        if kind == "conversation":
            if not re.fullmatch(r"C-[0-9]{4}(?:\.[0-9]+)?", uid or ""):
                raise ValueError("Invalid card ID")
            conversations.append((uid, source))
        elif kind != "doc" or not re.fullmatch(r"environment/docs/[^/]+\.md#.+", source or ""):
            raise ValueError("Unexpected card source")
    by_link = {link: uid for uid, link in reference.items()}
    resolved = [(uid, by_link[src], src) for uid, src in conversations if src in by_link]
    _show("Reference matches", resolved)
    allowed = {link: uid for uid, link in _mapping(eligible).items()}
    matches = [(uid, allowed[src], src) for uid, src in conversations if src in allowed]
    _show("Eligible matches", matches)

    ids = held.keys() & {ref_id for _, ref_id, _ in resolved}
    links = set(held.values()) & {src for _, src in conversations}
    print("Overlap by ID:", len(ids))
    print("Overlap by link:", len(links))
    if ids or links:
        raise ValueError("Held-out overlap")
    if len(resolved) != len(conversations) or len(matches) != len(conversations):
        raise ValueError("Incomplete card mapping")
    if any(uid.partition(".")[0] != original for uid, original, _ in matches):
        raise ValueError("Card ID disagrees with its eligible source")
