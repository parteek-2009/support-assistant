"""One fictional write. Only poll for the trace created by this run."""

import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from server.tracing import export, trace_client

ROOT = Path(__file__).resolve().parents[1]
EMAIL, PHONE, CUSTOMER = "fixture@example.org", "+1 (212) 555-0123", "fictional-person-42"


def check_private_data(row):
    raw = json.dumps(row, default=str)
    forbidden = [EMAIL, PHONE, CUSTOMER, "555-0123", "fixture@", "example.org", "555-0100"]
    forbidden.extend(os.getenv(name) for name in ("LANGFUSE_SECRET_KEY", "OPENAI_API_KEY",
                                                  "DATABASE_URL", "VESPER_PASSCODE"))
    if any(value and value in raw for value in forbidden):
        raise ValueError("Unexpected private data in the readback")

    # The SDK adds its public identifier in these two positions only. Check all
    # other fields, including nested application metadata, for the same value.
    public = os.environ["LANGFUSE_PUBLIC_KEY"]
    allowed = int(row.get("project_id") == public)
    allowed += int(row.get("metadata", {}).get("scope.attributes.public_key") == public)
    if raw.count(public) != allowed:
        raise ValueError("Public identifier in application data")


def main():
    logging.disable(logging.CRITICAL)
    load_dotenv(ROOT / ".env")
    client = trace_client()
    if client is None:
        raise SystemExit("Langfuse unavailable. Check server configuration.")
    source = next(line for line in (ROOT / "kb/facts.md").read_text("utf-8").splitlines()
                  if line.startswith("| plan.growth.price |"))
    message = f"{EMAIL} {PHONE}"
    # Exercise the original fact and an adjacent fictional contact in one run.
    combined = f"2026-09-01 212\u2011555\u20110100 {EMAIL}"
    trace_id = export(client, {"input": {"message": message, "customer_id": CUSTOMER},
                               "output": {"quote": (source, "2026-09-01"), "message": message},
                               "feedback": {"comment": message, "quote": (combined, combined)},
                               "error": message})
    if not trace_id:
        raise SystemExit("Test trace was blocked or unavailable.")
    client.flush()
    for _ in range(20):
        rows = client.api.observations.get_many(
            trace_id=trace_id, fields="core,basic,io,metadata,model,usage").data
        if rows:
            break
        time.sleep(1)
    if len(rows) != 1 or rows[0].trace_id != trace_id:
        raise SystemExit("Test trace not readable in Langfuse.")
    row = rows[0]
    check_private_data(row.model_dump())
    if (json.loads(row.input) != {"message": "[email] [phone]"} or
            row.metadata.get("feedback.comment") != "[email] [phone]" or
            row.metadata.get("feedback.quote") != "2026-09-01 [phone] [email]" or
            row.metadata.get("error") != "unavailable" or
            json.loads(row.output) != {"quote": "2026-09-01", "message": "[email] [phone]"}):
        raise SystemExit("Masked contacts or exact quote missing from readback.")
    print(f"Verified Langfuse trace {trace_id}: [email] [phone], exact quote 2026-09-01, "
          "adjacent phone and email masked, no raw fixture identifiers or secrets.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Langfuse check unavailable ({type(error).__name__}).") from None
