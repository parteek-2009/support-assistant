"""Read-only hybrid retrieval from the reviewed Neon cards."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import certifi
import psycopg

from .embeddings import query_vector

TOP_K = 8
CANDIDATES = 40
RRF_OFFSET = 60

KEYWORD = f"""
    WITH q AS (
        SELECT to_bm25query(to_tsvector('english'::regconfig, %s::text),
                            'public.cards_search_terms_bm25'::regclass) AS terms)
    SELECT id, source, text, search_terms <@> terms AS score
    FROM public.cards CROSS JOIN q
    WHERE (search_terms <@> terms) < 0
    ORDER BY score, id LIMIT {CANDIDATES}
"""
COSINE = f"""
    SELECT id, source, text, embedding <=> %s::vector AS score
    FROM public.cards WHERE embedding IS NOT NULL
    ORDER BY score FETCH FIRST {CANDIDATES} ROWS WITH TIES
"""


def rank_cards(keyword, semantic):
    """Equal scores share the first rank. Fuse positions, not incompatible raw scores."""
    # Exact cosine ranks every embedded card, even when no keywords match.
    if not semantic:
        raise ValueError("No meaning results")
    cards = {}
    for field, rows in (("bm25", keyword), ("cosine", semantic)):
        previous = None
        for position, (uid, source, text, score) in enumerate(rows, 1):
            if position == 1 or score != previous:
                rank = position
                previous = score
            card = cards.setdefault(uid, {"id": uid, "source": source, "text": text,
                                          "bm25": None, "cosine": None})
            if card["source"] != source or card["text"] != text:
                raise ValueError("Card changed during retrieval")
            if card[field] is None:
                card[field] = rank

    def order(card):
        ranks = (card["bm25"], card["cosine"])
        return -sum(1 / (RRF_OFFSET + r) for r in ranks if r), card["id"]

    if len(cards) < TOP_K:
        raise ValueError("Incomplete retrieval")
    return sorted(cards.values(), key=order)[:TOP_K]


class SearchUnavailable(Exception):
    pass


def connect_neon(dsn=None):
    db = psycopg.connect(dsn or os.environ["DATABASE_URL"], sslmode="verify-full",
                         sslrootcert=certifi.where(), connect_timeout=10)
    db.read_only = True
    return db


def search(query, model, connect=connect_neon):
    start = perf_counter()

    def branch(sql):
        began = perf_counter()
        arg = query
        name = "cosine" if sql == COSINE else "bm25"
        measurements = {}
        if sql == COSINE:
            arg = json.dumps(query_vector(model, query), allow_nan=False)
            measurements["embed"] = (perf_counter() - began) * 1000
        connecting = perf_counter()
        with connect() as db:
            querying = perf_counter()
            measurements[name + "_connect"] = (querying - connecting) * 1000
            if db.read_only is not True:
                raise ValueError("Expected a read-only connection")
            rows = db.execute(sql, (arg,)).fetchall()
            measurements[name + "_query"] = (perf_counter() - querying) * 1000
        return rows, (began - start) * 1000, (perf_counter() - start) * 1000, measurements

    # Separate connections prevent psycopg from serializing the two statements.
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            keyword = pool.submit(branch, KEYWORD)
            semantic = pool.submit(branch, COSINE)
            words, w_start, w_end, w_times = keyword.result()
            meaning, m_start, m_end, m_times = semantic.result()
        cards = rank_cards(words, meaning)
    except Exception:
        raise SearchUnavailable("Full search is unavailable") from None
    return {"cards": cards, "breakdown_ms": {**w_times, **m_times},
            "bm25_start_ms": w_start, "bm25_end_ms": w_end,
            "cosine_start_ms": m_start, "cosine_end_ms": m_end,
            "duration_ms": (perf_counter() - start) * 1000}


def search_queries(queries, model):
    """Overlap independent queries while bounding the number of Neon connections."""
    if not queries:
        return []
    start = perf_counter()

    def retrieve(query):
        began = (perf_counter() - start) * 1000
        return {"query": query, "start_ms": began, **search(query, model)}

    if len(queries) == 1:
        return [retrieve(queries[0])]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(retrieve, queries))
    seen = {}
    for result in results:
        for card in result["cards"]:
            evidence = card["source"], card["text"]
            if seen.setdefault(card["id"], evidence) != evidence:
                raise SearchUnavailable("Card changed between searches")
    return results
