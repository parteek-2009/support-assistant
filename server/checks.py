"""Each named check returns a failure reason or None. Check the unmasked evidence."""


import re
from decimal import Decimal

from .privacy import verified_quote
from .understand import CLARIFICATIONS


PROMISE = re.compile(
    r"\b(?:guaranteed|(?<!was )(?<!were )(?:fixed|back up|resolved) by \S+|"
    r"will be (?:refunded|fixed) within \S+|we will refund|you will receive a refund|"
    r"refund back within \S+|i promise|we guarantee|you will not lose|"
    r"will definitely|i will (?:email you|get back to you))\b")
NEGATED = re.compile(r"\b(?:not|cannot|never|no)(?: be)? $")


def promises(text):
    expanded = text.lower().replace("’", "'").replace("won't", "will not")
    words = " ".join(expanded.replace("'ll", " will").replace("n't", " not").split())
    return any(not NEGATED.search(words[:m.start()]) for m in PROMISE.finditer(words))


NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
DOLLARS = re.compile(rf"(?:\$|\bUSD\b)\s*({NUMBER})|({NUMBER})\s*(?:USD|dollars?)\b", re.I)


def amounts(text):
    return {Decimal((a or b).replace(",", "")) for a, b in DOLLARS.findall(text)}


def check(sentences, cards, facts):
    body = " ".join(s["text"] for s in sentences)
    sources = {**cards, **facts}
    refs = [r for s in sentences for r in s["citations"]]
    quote_error = None
    try:
        for ref in refs:
            verified_quote(sources.get(ref["id"], ""), ref["quote"])
    except ValueError:
        quote_error = "Quote missing or changed in the cited source."
    return {
        "citations": ("Missing citation on an answer." if any(
            not s["citations"] and s["text"] not in CLARIFICATIONS for s in sentences) else None),
        "amounts": ("Dollar amount absent from confirmed facts."
                    if amounts(body) - amounts("\n".join(facts.values())) else None),
        "promises": "Prohibited promise." if promises(body) else None,
        "quotes": quote_error,
        "sources": "Unavailable source ID." if any(r["id"] not in sources for r in refs) else None,
    }
