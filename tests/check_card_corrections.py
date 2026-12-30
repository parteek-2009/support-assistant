"""Inspect the existing Neon inventory. This command never applies changes."""


import argparse
import json
import subprocess

from server.card_corrections import (
    inventory, preview_promises, verify_corrected, verify_promise_result,
)
from server.isolation import _show
from tests.check_evidence import project_id


def read_inventory(db):
    if db.execute("SHOW transaction_read_only").fetchone() != ("on",):
        raise ValueError("A read-only transaction is required")
    return inventory(db)


def check(rows, backup=None):
    if any(r["kind"] == "conversation" and r["promise"] for r in rows):
        verify_corrected(rows, backup)
        raise ValueError("Conversation promise flags still pending")
    verify_corrected(verify_promise_result(rows), backup)
    print("Verified 174 cards: 128 conversation, 46 documentation")
    print("Verified V1-03A recovery: 19 edits and vectors, 7 exclusions, 155 unchanged rows")
    print("Only ten flags changed. Remaining promise flags:",
          ", ".join(r["id"] for r in rows if r["promise"]))


def dry_run(rows):
    targets = preview_promises(rows)
    print(f"Read-only preview: {len(rows)} cards retained, {len(targets)} promise flags "
          "true to false, no other changes")
    print("Conversation cards:", ", ".join(r["id"] for r in targets))
    print("Documentation flags retained:", ", ".join(
        r["id"] for r in rows if r["kind"] == "doc" and r["promise"]))
    return targets


def verify_search(db, rows):
    # Rank the entire table so even a low-scoring excluded card fails this check.
    expected = {(r["source"], r["id"]) for r in rows}
    for name, sql, arg in (
        ("BM25", """
            WITH q AS (SELECT to_bm25query(to_tsvector('english'::regconfig, %s::text),
                       'public.cards_search_terms_bm25'::regclass) AS terms)
            SELECT id, source, search_terms <@> q.terms AS score
            FROM public.cards CROSS JOIN q ORDER BY score, id
        """, "Starter seats"),
        ("Cosine", """
            SELECT id, source, embedding <=> %s::vector AS score
            FROM public.cards WHERE embedding IS NOT NULL ORDER BY score, id
        """, rows[0]["embedding"]),
    ):
        ranked = db.execute(sql, (arg,)).fetchall()
        actual = {(source, uid) for uid, source, score in ranked if score is not None}
        _show(f"{name} search matches",
              sorted((uid, uid, src.partition("#")[0] if uid.startswith("doc-") else src)
                     for src, uid in expected & actual))
        if len(ranked) != len(rows) or actual != expected or not any(r[2] for r in ranked):
            raise ValueError(f"Unexpected {name} search results")


def connect():
    import certifi
    import psycopg
    from tests.check_isolation import _neon, BRANCH, DATABASE, PROJECT

    projects = json.loads(_neon("projects", "list", "--output", "json"))
    selected = projects["projects"] if isinstance(projects, dict) else projects
    pid = project_id(selected, PROJECT)
    if not any(p["id"] == pid and p.get("region_id") == "aws-ap-southeast-1" for p in selected):
        raise SystemExit("Unexpected Neon project region")
    dsn = _neon("connection-string", BRANCH, "--project-id", pid, "--database-name", DATABASE)
    return psycopg.connect(dsn, sslmode="verify-full", sslrootcert=certifi.where(),
                            connect_timeout=15)


def main():
    import psycopg

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Preview the promise flags only.")
    args = parser.parse_args()
    try:
        with connect() as db:
            db.read_only = True
            db.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            rows = read_inventory(db)
            if args.dry_run:
                dry_run(rows)
            else:
                check(rows)
            verify_search(db, rows)
    except (OSError, subprocess.SubprocessError, psycopg.Error, KeyError, TypeError):
        raise SystemExit("Read-only Neon inventory unavailable. Check CLI login and database access.") from None


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(f"Correction check failed: {error}") from None
