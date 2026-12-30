"""Local inventory gate. Requires a signed-in Neon CLI, psycopg[binary] and certifi."""

import json
import re
import shutil
import subprocess
import sys

import certifi
import psycopg

from server.isolation import audit_cards

PROJECT = "larkline-support"
BRANCH = "main"
DATABASE = "neondb"


def _neon(*args):
    cli = shutil.which("neon.cmd" if sys.platform == "win32" else "neon")
    if not cli:
        raise SystemExit("Neon CLI unavailable")
    result = subprocess.run(
        [cli, *args, "--no-analytics"], stdin=subprocess.DEVNULL,
        capture_output=True, timeout=35, check=True,
    )
    return result.stdout.decode().strip()


def inventory():
    projects = json.loads(_neon("projects", "list", "--output", "json"))
    if isinstance(projects, dict):
        projects = projects["projects"]
    ids = [p["id"] for p in projects if p["name"] == PROJECT]
    if len(ids) != 1 or not re.fullmatch(r"[a-zA-Z0-9-]+", ids[0]):
        raise SystemExit("Expected exactly one matching Neon project")
    dsn = _neon("connection-string", BRANCH, "--project-id", ids[0], "--database-name", DATABASE)
    with psycopg.connect(
        dsn, sslmode="verify-full", sslrootcert=certifi.where(), connect_timeout=15
    ) as db:
        db.read_only = True
        if db.execute("SHOW transaction_read_only").fetchone() != ("on",):
            raise SystemExit("Read-only transaction required")
        return db.execute("SELECT id, kind, source FROM public.cards ORDER BY id").fetchall()


if __name__ == "__main__":
    try:
        cards = inventory()
    except (OSError, subprocess.SubprocessError, psycopg.Error, ValueError, KeyError):
        # Driver and CLI errors can include connection details.
        raise SystemExit("Neon inventory unavailable. Check CLI login and database access.") from None
    print(f"Neon read-only: {len(cards)} cards")
    try:
        audit_cards(cards)
    except ValueError as error:
        raise SystemExit(f"Isolation failed: {error}") from None
    print("Isolation passed")
