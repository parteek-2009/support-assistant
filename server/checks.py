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


# Capture the entire price first. A partial match could turn $129k into $129.
MULTIPLIER = {"k": 1_000, "thousand": 1_000, "m": 1_000_000, "million": 1_000_000,
              "b": 1_000_000_000, "billion": 1_000_000_000}
SCALE = "(?:" + "|".join(MULTIPLIER) + ")"
NUMBER = r"[+-]?[\d.,]+(?:[ \u00a0\u202f]\d{3})*"
DOLLARS = re.compile(
    rf"(?:\$|\bUSD(?=\s*[-+]?\.?\d))\s*({NUMBER}(?:\s*{SCALE}\b|\w+)?)"
    rf"|(?<![\w.,])({NUMBER}(?:\s*{SCALE})?)\s*(?:USD|(?:U\.?S\.?\s+)?dollars?)\b", re.I)
PRICE = re.compile(r"((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?|\.\d{1,2})\s*(" + SCALE + r")?", re.I)


def amounts(text):
    prices = set()
    for prefix, suffix in DOLLARS.findall(text):
        match = PRICE.fullmatch((prefix or suffix).rstrip(".,"))
        if not match:
            prices.add(None)  # Ambiguous amount, never authorize a numeric prefix.
            continue
        value, scale = match.groups(default="")
        prices.add(Decimal(value.replace(",", "")) * MULTIPLIER.get(scale.lower(), 1))
    return prices


# A citation group describes one sentence. Ignore internal dots in prices, hostnames
# and dotted abbreviations such as "e.g.".
SENTENCE_BREAK = re.compile(
    r"""(?<!\b[a-z]\.[a-z])(?:[.!?]["'”’)]*\s+|\n+)(?:[-*•]\s+)?["'“‘(]*[\w$]""", re.I)


def check(sentences, cards, facts):
    body = " ".join(s["text"] for s in sentences)
    allowed = amounts("\n".join(facts.values()))
    allowed.discard(None)
    sources = {**cards, **facts}
    refs = [r for s in sentences for r in s["citations"]]
    citation_error = None
    if any(SENTENCE_BREAK.search(s["text"]) for s in sentences):
        citation_error = "Split the reply into individual sentences and cite each separately."
    elif any(not s["citations"] and s["text"] not in CLARIFICATIONS for s in sentences):
        citation_error = "Missing citation on an answer."
    quote_error = None
    try:
        for ref in refs:
            verified_quote(sources.get(ref["id"], ""), ref["quote"])
    except ValueError:
        quote_error = "Quote missing or changed in the cited source."
    return {
        "citations": citation_error,
        "amounts": ("Dollar amount absent from confirmed facts."
                    if amounts(body) - allowed else None),
        "promises": "Prohibited promise." if promises(body) else None,
        "quotes": quote_error,
        "sources": "Unavailable source ID." if any(r["id"] not in sources for r in refs) else None,
    }
