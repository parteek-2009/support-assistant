"""Explicit observations only. No automatic prompt or exception capture."""

import os
from collections import OrderedDict
from threading import Lock

import httpx

from .draft import MODEL as WRITER, confirmed
from .privacy import safe_trace
from .understand import MODEL


class TraceDelivery:
    """The default OTLP transport retries failures and hides them from the caller."""

    def __init__(self):
        self.http = httpx.Client(
            base_url=os.environ["LANGFUSE_BASE_URL"].rstrip("/") + "/",
            auth=(os.environ["LANGFUSE_PUBLIC_KEY"], os.environ["LANGFUSE_SECRET_KEY"]),
            timeout=1,
        )
        self.receipts = OrderedDict()
        self.lock = Lock()

    def export(self, spans):
        from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
        from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceResponse
        from opentelemetry.sdk.trace.export import SpanExportResult

        accepted = False
        try:
            response = self.http.post(
                "api/public/otel/v1/traces", content=encode_spans(spans).SerializeToString(),
                headers={"Content-Type": "application/x-protobuf", "x-langfuse-ingestion-version": "4"},
            )
            if response.is_success:
                receipt = ExportTraceServiceResponse.FromString(response.content)
                accepted = not receipt.partial_success.rejected_spans
        except Exception:
            pass  # Transport errors may contain private data. Never log or requeue the batch.
        with self.lock:
            for span in spans:
                uid = f"{span.context.trace_id:032x}"
                self.receipts[uid] = accepted and self.receipts.get(uid, True)
            # A closed tab can miss its display acknowledgement. Keep only recent statuses.
            while len(self.receipts) > 256:
                self.receipts.popitem(last=False)
        return SpanExportResult.SUCCESS if accepted else SpanExportResult.FAILURE

    def shutdown(self):
        self.http.close()


def delivered(client, trace_id):
    delivery = getattr(client, "vesper_delivery", None)
    if not isinstance(delivery, TraceDelivery):
        return True
    try:
        client.flush()
    except Exception:
        return False
    with delivery.lock:
        return delivery.receipts.pop(trace_id, False)


def trace_client():
    if not all(os.getenv(key) for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY",
                                          "LANGFUSE_BASE_URL")):
        return None
    try:
        from langfuse import Langfuse

        delivery = TraceDelivery()
        client = Langfuse(timeout=1, span_exporter=delivery, flush_interval=.1)
        client.vesper_delivery = delivery
        return client
    except Exception:
        return None


def export(client, data, *, confirm=True):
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
        return root.trace_id if not confirm or delivered(client, root.trace_id) else None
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
        return False
    review = saved["review"]
    try:
        fields = dict(
            trace_id=trace_id, name="draft_rating",
            data_type="BOOLEAN", value=int(review["rating"] == "up"),
            comment=masked_feedback(review["reason"]) if review["reason"] else None,
            metadata={"comments": [masked_feedback(text) for text in review["comments"]],
                      "final_text": masked_feedback(saved["final_text"])},
        )
        uid = str(review["version"])
        if isinstance(getattr(client, "vesper_delivery", None), TraceDelivery):
            # The high-level score queue automatically retries a failed export.
            from langfuse.api.scores.types.create_score_request import CreateScoreRequest
            result = client.api.scores.create(request=[CreateScoreRequest(id=uid, **fields)],
                                              request_options={"max_retries": 0})
            return not getattr(result, "rejected", 0)
        client.create_score(score_id=uid, **fields)
        return True
    except Exception:
        # Scoring is best effort. A saved reply stays saved even if tracing is down.
        return False
