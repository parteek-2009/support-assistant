"""Explicit observations only. No automatic prompt or exception capture."""

import os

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
        root.end()
        return root.trace_id
    except Exception:
        # A blocked or unavailable trace must not block the request or be replayed.
        return None
