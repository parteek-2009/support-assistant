"""Two read-only searches on the existing Singapore project. No model API calls."""

import json
from functools import partial

from server.embeddings import load_model
from server.privacy import safe_trace
from server.search import connect_neon, search
from tests.check_evidence import project_id
from tests.check_isolation import BRANCH, DATABASE, PROJECT, _neon


def main():
    projects = json.loads(_neon("projects", "list", "--output", "json"))
    if isinstance(projects, dict):
        projects = projects["projects"]
    pid = project_id(projects, PROJECT)
    if not any(p["id"] == pid and p["region_id"] == "aws-ap-southeast-1" for p in projects):
        raise ValueError("Wrong region")
    dsn = _neon("connection-string", BRANCH, "--project-id", pid, "--database-name", DATABASE)
    connect = partial(connect_neon, dsn)
    with connect() as db:
        if db.execute("SHOW transaction_read_only").fetchone() != ("on",):
            raise ValueError("Read-only connection required")
        if db.execute("SELECT count(*) FROM public.cards").fetchone() != (174,):
            raise ValueError("Unexpected inventory")
    print("Singapore larkline-support / neondb, read only, 174 cards")
    model = load_model()
    for name, query in (("keyword", "Growth seats"),
                        ("paraphrase", "How many colleagues can join my team on Growth?")):
        result = search(query, model, connect)
        cards = safe_trace(result)["cards"]
        if len(cards) != 8 or len({item["id"] for item in cards}) != 8:
            raise ValueError("Expected eight distinct references")
        if name == "keyword" and not any(item["bm25"] for item in cards):
            raise ValueError("Keyword matches missing")
        if not any(item["cosine"] for item in cards):
            raise ValueError("Meaning matches missing")
        start = max(result["bm25_start_ms"], result["cosine_start_ms"])
        end = min(result["bm25_end_ms"], result["cosine_end_ms"])
        if end <= start:
            raise ValueError("Search branches did not overlap")
        print(f"{name}: overlap {end - start:.2f} ms, total {result['duration_ms']:.2f} ms")
        print("Rank | Reference | BM25 | Cosine")
        for i, item in enumerate(cards, 1):
            print(i, item["id"], item["bm25"] or "-", item["cosine"] or "-", sep=" | ")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Read-only retrieval check failed ({type(error).__name__}).") from None
