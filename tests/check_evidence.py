"""Local evidence inventory. Run with the same Neon CLI setup as check_isolation."""

# V1-03A reviewed 64 cards and retained 174 searchable cards. The default
# check still expects the original 181. With --current, whole-thread labels
# and solved status can flag a solved question in a mixed conversation.
# Reviewed omissions can also break continuous answer matches. Legacy promise
# flags describe stored metadata. Check the source and the approved cuts
# before treating any warning as a reason to change a card.

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from server.evidence import conversation_flags, facts, flags, valid_section
from server.isolation import _identities, _mapping, _show as show_matches, audit_cards


def check(cards, *, baseline=True):
    counts = Counter(kind for _, kind, *_ in cards)
    print(f"Inventory: {len(cards)} cards, {counts['conversation']} conversation, {counts['doc']} doc")
    if len({card[0] for card in cards}) != len(cards):
        raise ValueError("Duplicate card IDs")
    if baseline and counts != {"conversation": 133, "doc": 48}:
        raise ValueError("Inventory differs from 181-card baseline")


def project_id(projects, name):
    ids = [p["id"] for p in projects if p["name"] == name]
    if len(ids) != 1 or not re.fullmatch(r"[a-zA-Z0-9-]+", ids[0]):
        raise SystemExit("Expected one matching Neon project")
    return ids[0]


def inventory():
    import certifi
    import psycopg
    from tests.check_isolation import _neon, BRANCH, DATABASE, PROJECT

    try:
        projects = json.loads(_neon("projects", "list", "--output", "json"))
        pid = project_id(projects["projects"] if isinstance(projects, dict) else projects, PROJECT)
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


def thread_label(value):
    return value if value in ("kb", "account", "bug", "ops") else "unknown"


def thread_labels(identities, lines):
    links = _mapping(identities)
    labels = {}
    for line in lines:
        rung = json.loads(line)
        link = links.get(rung["id"])
        if not link or link in labels:
            raise ValueError("Missing or duplicate V0 label mapping")
        labels[link] = (rung["id"], thread_label(rung["rung"]))
    show_matches("V0 label IDs resolved", [(uid, link) for link, (uid, _) in labels.items()])
    return labels


def report_finding(number, kind, uid, src, issues):
    # Isolation verifies conversation IDs and links. Never echo free-form doc headings.
    if kind == "doc":
        if not re.fullmatch(r"doc-[a-z]+(?:-[a-z]+)*-\d{1,4}", uid or ""):
            uid = f"document-row-{number}"
        src = "doc"
    print(uid, src, ", ".join(issues))


def audit(cards, *, baseline=True):
    """Always verify isolation and sources. Only V1-03 pins the prepared inventory."""
    check(cards, baseline=baseline)
    audit_cards([c[:3] for c in cards])
    root = Path(__file__).resolve().parents[1]
    eligible = root / "docs/v0/ingest-set.jsonl"
    rows = {row["link"]: row for row in map(json.loads, eligible.read_text("utf-8-sig").splitlines())}
    if len(rows) != 250:
        raise ValueError("Expected 250 eligible sources")
    pages = {p.relative_to(root).as_posix(): p for p in (root / "environment/docs").glob("*.md")
             if p.name != "old-pricing.md" and not p.is_symlink()}
    matches = [(uid, rows[src]["id"], src) for uid, kind, src, *_ in cards if kind == "conversation"]
    show_matches("Conversation excerpts matched", matches)
    prepared = {}
    if baseline:
        for line in (root / "kb/cards.jsonl").read_text("utf-8-sig").splitlines():
            card = json.loads(line)
            prepared[card["source"], card["id"]] = card["text"]
        matched = [(uid, uid, src) for uid, _, src in matches if (src, uid) in prepared]
        show_matches("Prepared conversation links and IDs matched", matched)
    v0 = eligible.parent
    labels = thread_labels(_identities(v0 / "conversations.jsonl"),
                           (v0 / "rungs.jsonl").read_text("utf-8-sig").splitlines())
    linked = [(uid, labels[src][0], src) for uid, _, src in matches if src in labels]
    show_matches("Labels linked", linked)
    if len(linked) != len(matches):
        raise ValueError("Incomplete thread labels")
    print("Whole-thread labels:", dict(Counter(labels[src][1] for _, _, src in linked)))
    findings = {}
    for number, (uid, kind, src, text, promise) in enumerate(cards, 1):
        issues = list(flags(text))
        if kind == "conversation" and labels[src][1] != "kb":
            issues.append("thread label " + labels[src][1])
        if baseline and prepared.get((src, uid)) != text:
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
            report_finding(number, kind, uid, src, issues)
    print("Cards requiring review:", len(findings))
    print("Review signals:", dict(Counter(reason for issues in findings.values() for reason in issues)))
    return findings


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true",
                        help="Audit current inventory without comparing to the original 181 cards.")
    return parser.parse_args(argv)


if __name__ == "__main__":
    options = parse_args()
    try:
        lines = Path("kb/facts.md").read_text("utf-8-sig").splitlines()
        confirmed = facts(lines)
        print(f"Facts: {len(confirmed)} verbatim, 8 unconfirmed excluded")
        cards = inventory()
        print("Neon read-only transaction verified")
        audit(cards, baseline=not options.current)
    except ValueError as error:
        raise SystemExit(f"Evidence audit failed: {error}") from None
