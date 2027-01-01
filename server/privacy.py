"""Trace-only copies. Never change the evidence used to check a quote."""

import math
import os
import re

from .evidence import _masked
from .understand import CLARIFICATIONS, HANDOFFS

_FIXED_TEXT = {*CLARIFICATIONS, *CLARIFICATIONS.values(), *HANDOFFS.values()}

_UNSAFE = re.compile(
    r"@|://|www\.|(?:sk|pk)-\w|bearer\s|"
    r"\b(?:password|passcode|api[_ -]?key|secret)\s*(?:[:=]|\bis\b)|"
    r"(?:customer|account|workspace|user|session)[_ -]?(?:id|[:=#-])|"
    r"\b(?:customer|ticket|workspace|user|session)\s+(?:[a-z]+[-_])?\d+|"
    r"\b(?:ws|acct|usr|cus|org|c)[_-]\w*\d\w*|"
    r"(?:\d[\s./()+-]*){7}|[a-z0-9_-]{28,}", re.I)
# Free text may contain a single name, lowercase names or bare account numbers.
# Keep only recognisable support terms on the trace copy. Never guess a name by case.
_TERMS = frozenset("""
    kb account bug ops unclear not sure
    growth starter plan plans pricing price cost monthly credits team seat seats
    invite members subscription trial billing refund payment invoice renewal limits
    sender senders sending send campaign campaigns email calls replies messages
    integration settings domain import timezone schedule login password reset change api key
    how what when where which many can i the a to for of my is on in and or about
    effective call contact from with
""".split())
_TOKEN = re.compile(r"\[phone\]|\[email\]|\d{4}-\d\d-\d\d|[\w'-]+|[^\s.,?!:]+")
_DATE = re.compile(r"(?<![\w+-])(\d{4}-\d\d-\d\d)(?!\w|-\d)")
_SEPARATORS = str.maketrans({**dict.fromkeys("‐‑‒–—−", "-"),
                             **dict.fromkeys("\u00a0\u2007\u2009\u202f", " ")})


def _text(value):
    for name in ("VESPER_PASSCODE", "OPENAI_API_KEY", "DATABASE_URL",
                 "LANGFUSE_SECRET_KEY", "LANGFUSE_PUBLIC_KEY"):
        secret = os.getenv(name)
        if secret and secret in value:
            return None
    if value in _FIXED_TEXT:
        return value
    text = re.sub(r"[\w.!#$%&'*+/=?^_\x60{|}~-]+@[\w.-]+\.\w+", "[email]", value)
    # Isolate dates before phone matching. The existing masker validates each date.
    masked = "".join(_masked(part) for part in _DATE.split(text.translate(_SEPARATORS)))
    scan = _DATE.sub("", masked)
    if _UNSAFE.search(scan):
        return None

    def public_term(match):
        token = match[0]
        if token in ("[email]", "[phone]") or _DATE.fullmatch(token) or token.lower() in _TERMS:
            return token
        return "[redacted]"

    return _TOKEN.sub(public_term, masked)


def verified_quote(source: str, quote: str) -> str | None:
    if not quote.strip() or quote not in source:
        raise ValueError("Evidence quote does not match its source")
    return _text(quote)


def safe_trace(data):
    """Only export explicitly selected fields. Never forward raw source URLs or errors."""
    safe = _fields(data)
    if not safe:
        raise ValueError("No safe trace data")
    return safe


def _fields(data):
    safe = {}
    for key, value in data.items():
        if key in ("input", "output", "feedback", "understand"):
            if nested := _fields(value):
                safe[key] = nested
        elif key in ("issues", "cards", "searches"):
            rows = [row for row in map(_fields, value) if row]
            if rows:
                safe[key] = rows
        elif key == "quote":
            if not isinstance(value, tuple) or len(value) != 2:
                raise ValueError("Quote requires a source")
            if quote := verified_quote(*value):
                safe[key] = quote
        elif key in ("message", "query", "comment", "label", "question",
                     "private_reason", "confidence"):
            if text := _text(value):
                safe[key] = text
        elif key == "id":
            if not re.fullmatch(r"C-\d+(?:\.\d+)?|doc-[a-z-]+-\d+", value):
                raise ValueError("Unsafe source reference")
            safe[key] = value
        elif key in ("bm25", "cosine"):
            if value is not None and type(value) is not int:
                raise ValueError("Invalid rank")
            safe[key] = value
        elif key in ("input_tokens", "output_tokens", "cost_usd", "duration_ms", "message_chars",
                     "bm25_start_ms", "bm25_end_ms", "cosine_start_ms", "cosine_end_ms"):
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Invalid measurement")
            safe[key] = value
        elif key == "error":
            safe[key] = value if value in ("search", "understand") else "unavailable"
    return safe
