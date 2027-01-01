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


def verify_invitation(text):
    """Check the practice case's explicit claims. Meaning still needs human review."""
    text = text.replace("’", "'").replace("‑", "-")
    condition = r"\bif\b[^,;.!?]*\bstarter\b"
    if not re.search(condition, text):
        raise ValueError("Starter must be conditional")
    sentences = re.split(r"[.!?]\s+", text)
    limit = r"\b(?:two|2)[ -]seats?\b|\bseats? (?:is |of |limit (?:is |of ))(?:two|2)\b"
    # A limit mentioned for Growth does not establish Starter's limit.
    clauses = re.split(r"\bgrowth\b|[.!?]\s+", text)
    if not any("starter" in clause and re.search(limit, clause) for clause in clauses):
        raise ValueError("Missing Starter two-seat limit")
    consequence = (r"\b(?:exceed\w*|over|beyond|above|prevent\w*|block\w*|can't|cannot|"
                   r"won't|unable|not enough|need\w*|require\w*|upgrade\w*|too many|reach\w*)\b")
    if re.search(r"\b(?:not|never|n't) (?:exceed|prevent|block|require|need|go over)", text):
        raise ValueError("Contradictory invitation explanation")
    if not any(re.search(r"\b(?:third|3rd|three|3)\b", s) and re.search(consequence, s)
               for s in sentences):
        raise ValueError("Missing consequence for the third invitation")
    # An 'if' clause sets out a possibility. Do not treat it as an account assertion.
    assertions = re.sub(r"\bif\b[^,;.!?]*", "", text)
    if re.search(r"2\s*/\s*2|you(?:'re| are) on|you(?:'ve| have)? (?:already )?used|"
                 r"your plan is|the cause is|both seats are (?:taken|occupied)", assertions):
        raise ValueError("Unconfirmed account state")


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
        verify_invitation(text)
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
