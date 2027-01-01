"""Explicit observations only. No automatic prompt or exception capture."""

import os

from .draft import MODEL as WRITER, confirmed
from .privacy import safe_trace
from .understand import MODEL


def trace_client():
    if not all(os.getenv(key) for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY",
                                          "LANGFUSE_BASE_URL")):
        return None
    try:
        from langfuse import Langfuse

        return Langfuse(timeout=5)
    except Exception:
        return None


def export(client, data):
    if client is None:
        return None
    try:
        safe = safe_trace(data)
        inputs, output = safe.pop("input", None), safe.pop("output", None)
        usage = safe.pop("understand", None)
        searches = safe.pop("searches", [])
        attempts = data.get("attempts", [])
        if attempts and "message" in attempts[-1]:
            if any(attempts[-1]["checks"].values()):
                safe["outcome"] = "failed"
            elif attempts[-1].get("withheld"):
                safe["outcome"] = "withheld"
            else:
                safe["outcome"] = "corrected" if len(attempts) == 2 else "passed"
        card_ids = {c["id"] for search in searches for c in search["cards"]}
        root = client.start_observation(name="Vesper", input=inputs, output=output, metadata=safe)
        if usage:
            root.start_observation(
                name="Understand", as_type="generation", input=inputs, output=output, model=MODEL,
                usage_details={"input": usage["input_tokens"], "output": usage["output_tokens"]},
                cost_details={"total": usage["cost_usd"]},
                metadata={"duration_ms": usage["duration_ms"]},
            ).end()
        for result in searches:
            query = result.pop("query", None)
            root.start_observation(
                name="Search", as_type="retriever", input={"query": query} if query else None,
                output={"cards": result.pop("cards")}, metadata=result,
            ).end()
        for number, attempt in enumerate(attempts, 1):
            if "message" in attempt:
                masked = safe_trace(attempt)
                sources = [ref for ref in attempt["sources"] if ref in card_ids or ref in confirmed()]
                root.start_observation(
                    name="Write", as_type="generation", model=WRITER,
                    output=masked.get("message", "[redacted]"),
                    usage_details={"input": masked["input_tokens"], "output": masked["output_tokens"]},
                    cost_details={"total": masked["cost_usd"]},
                    metadata={"attempt": number, "duration_ms": masked["duration_ms"], "sources": sources},
                ).end()
            root.start_observation(
                name="Safety checks", as_type="guardrail",
                output={key: reason or "pass" for key, reason in attempt["checks"].items()},
                metadata={"attempt": number, "duration_ms": attempt["check_ms"]},
            ).end()
        root.end()
        return root.trace_id
    except Exception:
        # A blocked or unavailable trace must not block the request or be replayed.
        return None


def masked_feedback(text):
    try:
        return safe_trace({"comment": text})["comment"]
    except ValueError:
        return "[redacted]"


def failed_comment(client, trace_id, text):
    """A failed draft can receive private feedback but never a rating."""
    if client is None:
        return
    try:
        client.create_event(name="Private feedback", trace_context={"trace_id": trace_id},
                            output=masked_feedback(text))
    except Exception:
        return  # The comment already committed in Neon.


def score(client, trace_id, saved):
    """Attach the review after commit. Never export an unfiltered edit or comment."""
    if client is None or not trace_id:
        return
    review = saved["review"]
    try:
        client.create_score(
            trace_id=trace_id, score_id=str(review["version"]), name="draft_rating",
            data_type="BOOLEAN", value=int(review["rating"] == "up"),
            comment=masked_feedback(review["reason"]) if review["reason"] else None,
            metadata={"comments": [masked_feedback(text) for text in review["comments"]],
                      "final_text": masked_feedback(saved["final_text"])},
        )
    except Exception:
        # Scoring is best effort. A saved reply stays saved even if tracing is down.
        return
