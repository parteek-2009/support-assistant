"""Local evidence inventory. Run with the same Neon CLI setup as check_isolation."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from server.evidence import conversation_flags, facts, flags, valid_section
from server.isolation import _identities, audit_cards


def check(cards):
    counts = Counter(kind for _, kind, *_ in cards)
    print(f"Neon: {len(cards)} cards, {counts['conversation']} conversation, {counts['doc']} doc")
    if len({card[0] for card in cards}) != len(cards):
        raise ValueError("Duplicate card IDs")
    if counts != {"conversation": 133, "doc": 48}:
        raise ValueError("Inventory differs from 181-card baseline")


def project_id(projects):
    from tests.check_isolation import PROJECT
    ids = [p["id"] for p in projects if p["name"] == PROJECT]
    if len(ids) != 1 or not re.fullmatch(r"[a-zA-Z0-9-]+", ids[0]):
        raise SystemExit("Expected one matching Neon project")
    return ids[0]


def inventory():
    import certifi
    import psycopg
    from tests.check_isolation import _neon, BRANCH, DATABASE

    try:
        projects = json.loads(_neon("projects", "list", "--output", "json"))
        pid = project_id(projects["projects"] if isinstance(projects, dict) else projects)
        dsn = _neon("connection-string", BRANCH, "--project-id", pid, "--database-name", DATABASE)
        with psycopg.connect(dsn, sslmode="verify-full", sslrootcert=certifi.where(),
                             connect_timeout=15) as db:
            db.read_only = True
            if db.execute("SHOW transaction_read_only").fetchone() != ("on",):
                raise SystemExit("Read-only transaction required")
            return db.execute(
                "SELECT id, kind, source, text, promise FROM public.cards ORDER BY id"
            ).fetchall()
    except (OSError, subprocess.SubprocessError, psycopg.Error, ValueError, KeyError, TypeError):
        raise SystemExit("Neon inventory unavailable. Check CLI login and access.") from None


def audit(cards):
    check(cards)
    audit_cards([c[:3] for c in cards])
    root = Path(__file__).resolve().parents[1]
    eligible = root / "docs/v0/ingest-set.jsonl"
    rows = {row["link"]: row for row in map(json.loads, eligible.read_text("utf-8-sig").splitlines())}
    if len(rows) != 250:
        raise ValueError("Expected 250 eligible sources")
    pages = {p.relative_to(root).as_posix(): p for p in (root / "environment/docs").glob("*.md")
             if p.name != "old-pricing.md" and not p.is_symlink()}
    matches = [(uid, rows[src]["id"], src) for uid, kind, src, *_ in cards if kind == "conversation"]
    print("Conversation excerpts matched:", len(matches))
    for match in matches[:2]:
        print(*match)
    baseline = {}
    for line in (root / "kb/cards.jsonl").read_text("utf-8-sig").splitlines():
        card = json.loads(line)
        baseline[card["source"], card["id"]] = card["text"]
    matched = [(uid, uid, src) for uid, kind, src, *_ in cards
               if kind == "conversation" and (src, uid) in baseline]
    print("Prepared conversation links and IDs matched:", len(matched))
    for match in matched[:2]:
        print(*match)
    v0 = eligible.parent
    identities = dict(_identities(v0 / "conversations.jsonl"))
    labels = {}
    for line in (v0 / "rungs.jsonl").read_text("utf-8-sig").splitlines():
        rung = json.loads(line)
        link = identities[rung["id"]]
        if link in labels:
            raise ValueError("Duplicate V0 label mapping")
        labels[link] = (rung["id"], rung["rung"])
    print("V0 label IDs resolved:", len(labels))
    for link in list(labels)[:2]:
        print(labels[link][0], link)
    linked = [(uid, labels[src][0], src) for uid, _, src in matches if src in labels]
    print("Labels linked:", len(linked))
    for match in linked[:2]:
        print(*match)
    if len(linked) != len(matches):
        raise ValueError("Incomplete thread labels")
    print("Whole-thread labels:", dict(Counter(labels[src][1] for _, _, src in linked)))
    findings = {}
    for uid, kind, src, text, promise in cards:
        issues = list(flags(text))
        if kind == "conversation" and labels[src][1] != "kb":
            issues.append("thread label " + labels[src][1])
        if baseline.get((src, uid)) != text:
            issues.append("changed since card preparation")
        if promise:
            issues.append("legacy promise flag")
        if kind == "conversation":
            issues.extend(conversation_flags(rows[src], text))
        else:
            path, _, heading = src.partition("#")
            if path not in pages or not valid_section(pages[path].read_text("utf-8-sig"), heading, text):
                issues.append("section mismatch")
        if issues:
            findings[uid] = issues
            print(uid, src, ", ".join(issues))
    print("Cards requiring review:", len(findings))
    print("Review signals:", dict(Counter(reason for issues in findings.values() for reason in issues)))
    return findings


if __name__ == "__main__":
    try:
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        confirmed = facts(lines)
        if confirmed != [line for line in lines if "| confirmed |" in line]:
            raise ValueError("Confirmed fact text changed")
        print(f"Facts: {len(confirmed)} verbatim, 8 unconfirmed excluded")
        audit(inventory())
    except ValueError as error:
        raise SystemExit(f"Evidence audit failed: {error}") from None
