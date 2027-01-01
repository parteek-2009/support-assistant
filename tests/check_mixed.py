"""Offline gate. Never send requests or generate new observations here."""

import hashlib
import json
import re
from pathlib import Path

CASES = {
    "mixed": "How much does a new Growth subscription cost monthly? Also, none of my calls went out yesterday. Can you check why?",
    "dependent": "I see 'Seat limit reached' when inviting a third person. How do the Starter and Growth seat limits affect this invitation?",
    "independent": "What does a new Growth subscription cost monthly? Also, how long is the free trial?",
}
ROOT = Path(__file__).resolve().parents[1]
REPORTS = Path.home() / ".vesper" / "v1-t2a"


def build_id():
    digest = hashlib.sha256(json.dumps(CASES, sort_keys=True).encode())
    for path in [*sorted((ROOT / "server").glob("*.py")), ROOT / "kb/facts.md",
                 ROOT / "server/requirements.txt", ROOT / "tests/measure_mixed.py"]:
        digest.update(path.name.encode() + b"\0" + path.read_text("utf-8").encode())
    return digest.hexdigest()


def verify(row, name):
    if row.get("build") != build_id():
        raise ValueError("Different pipeline build")
    if row.get("message") != CASES[name]:
        raise ValueError("Unexpected practice message")
    expected = {"mixed": ["account", "kb"], "dependent": ["kb"], "independent": ["kb", "kb"]}
    if sorted(row.get("labels", [])) != expected[name]:
        raise ValueError("Unexpected Luna routing")
    text = row["reply"].lower()
    if name == "mixed":
        if re.search(r"\b(calls?|logs?|investigat\w*|account|yesterday)\b", text):
            raise ValueError("Private issue in customer reply")
        if "log" not in row["private"].lower():
            raise ValueError("Missing account explanation")
    if name in ("mixed", "independent"):
        if not all(word in text for word in ("growth", "129", "month")) or "99" in text:
            raise ValueError("Missing current Growth price")
    if name == "dependent":
        if not all(word in text for word in ("starter", "seat", "if")) or not re.search(
                r"\b(third|3rd|three|3)\b", text) or not re.search(r"\b(2|two)\b", text):
            raise ValueError("Missing conditional seat explanation")
        if re.search(r"2/2|you (are|have) (on|used)|the cause is", text):
            raise ValueError("Unconfirmed account state")
    if name == "independent" and not re.search(r"\b(7|seven)[ -]days?", text):
        raise ValueError("Missing trial length")
    searches = row["searches"]
    if len(searches) != row["labels"].count("kb") or any(
            len(s["ids"]) != 8 or len(set(s["ids"])) != 8 or "doc-faq-4" in s["ids"] for s in searches):
        raise ValueError("Unexpected retrieved evidence")
    if max(s["start_ms"] for s in searches) >= min(s["start_ms"] + s["duration_ms"] for s in searches):
        raise ValueError("Independent searches must overlap")
    attempts = row.get("attempts", [])
    passed = dict(sources=None, quotes=None, promises=None, amounts=None, citations=None)
    if (len(attempts) not in (1, 2) or attempts[-1]["checks"] != passed or
            not attempts[-1]["sources"] or not row["reply"] or
            (len(attempts) == 2 and not any(attempts[0]["checks"].values()))):
        raise ValueError("Missing checked reply")
    if not 0 < row["cost_usd"] < 0.05 or not row["duration_ms"] > 0:
        raise ValueError("Invalid cost or elapsed time")


def main():
    for name in CASES:
        path = REPORTS / build_id() / (name + ".json")
        if not path.is_file():
            raise SystemExit(f"Missing {name} observation for this build. Live trials require approval.")
        row = json.loads(path.read_text("utf-8"))
        verify(row, name)
        print(f"{name}: {row['labels']}, {len(row['searches'])} KB searches, "
              f"{len(row['attempts'])} attempt(s), {row['duration_ms']/1000:.2f}s, "
              f"${row['cost_usd']:.6f}. Checked with no API calls.")


if __name__ == "__main__":
    main()
