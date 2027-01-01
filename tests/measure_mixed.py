"""One explicitly approved live practice run. The Genesis gate only reads its results."""

import argparse
import json
import logging
import os
from time import perf_counter
from unittest.mock import patch

import httpx
from dotenv import load_dotenv

from server.app import generate_reply
from server.embeddings import load_model
from server.evidence import _masked
from server.search import connect_neon
from tests.check_evidence import project_id
from tests.check_isolation import BRANCH, DATABASE, PROJECT, _neon
from tests.check_mixed import CASES, REPORTS, ROOT, build_id


def observation(name, result, trace, elapsed):
    return {
        "build": build_id(), "message": CASES[name],
        "labels": [issue["label"] for issue in result["issues"]],
        "private": _masked(" ".join(i.get("private_reason", "") for i in result["issues"])),
        "reply": _masked(" ".join(s["text"] for s in result.get("reply", {}).get("sentences", []))),
        "searches": [{"start_ms": s["start_ms"], "duration_ms": s["duration_ms"],
                      "ids": [c["id"] for c in s["cards"]]} for s in trace["searches"]],
        "attempts": [{k: v for k, v in a.items() if k != "message"} for a in trace.get("attempts", [])],
        "understand": trace["understand"], "cost_usd": trace["cost_usd"], "duration_ms": elapsed,
    }


def reserve(payload, remaining):
    # Conservative byte bound for short inputs including the schema, plus framing overhead.
    rate = {"gpt-6-luna": 0.10, "gpt-6.1-terra": 1.00}[payload["model"]]
    payload["max_output_tokens"] = 1200
    upper = len(json.dumps(payload).encode()) + 2048 + 5 * payload["max_output_tokens"]
    if rate * upper / 1_000_000 > remaining:
        raise ValueError("Practice budget exhausted")
    return rate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-usd", required=True, type=float)
    budget = parser.parse_args().approved_usd
    if not 0 < budget <= 0.10:
        raise ValueError("Invalid trial limit")
    directory = REPORTS / build_id()
    if directory.exists():
        raise SystemExit("Current build already has a trial directory. Review it before further spending.")
    logging.disable(logging.CRITICAL)
    load_dotenv(ROOT / ".env")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OpenAI is unavailable.")
    projects = json.loads(_neon("projects", "list", "--output", "json"))
    pid = project_id(projects["projects"] if isinstance(projects, dict) else projects, PROJECT)
    os.environ["DATABASE_URL"] = _neon("connection-string", BRANCH, "--project-id", pid,
                                       "--database-name", DATABASE)
    with connect_neon() as db:
        if not db.read_only or db.execute("SELECT count(*) FROM public.cards").fetchone() != (174,):
            raise ValueError("Unexpected practice database")
    model = load_model()
    post = httpx.post

    def limited_post(url, **kwargs):
        nonlocal budget
        rate = reserve(kwargs["json"], budget)
        response = post(url, **kwargs)
        response.raise_for_status()
        usage = response.json()["usage"]
        budget -= rate * (usage["input_tokens"] + 5 * usage["output_tokens"]) / 1_000_000
        print(f"Remaining approved allowance ${budget:.6f}", flush=True)
        return response

    directory.mkdir(parents=True)
    for name, question in CASES.items():
        print(f"Running {name}", flush=True)
        trace = {}
        start = perf_counter()
        with patch("httpx.post", new=limited_post):
            result = generate_reply(question, model, trace)
        row = observation(name, result, trace, (perf_counter() - start) * 1000)
        with (directory / (name + ".json")).open("x", encoding="utf-8") as file:
            json.dump(row, file, indent=2)
        print(f"{name} {row['labels']} ${row['cost_usd']:.6f}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Practice run stopped ({type(exc).__name__}). Check usage before retrying.") from None
