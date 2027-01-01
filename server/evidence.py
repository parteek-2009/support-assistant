"""Read-only checks on existing Vesper evidence."""

import re
from datetime import date

QUOTE = re.compile(r"^[^\S\n]*(?:>|On .+(?:\n[^\n]*){0,2}\s+wrote:|From:|-+ ?(?:Original Message|Forwarded))",
                   re.I | re.M)
UNRESOLVED = re.compile(r"\b(?:unresolved|still (?:not working|broken|fails?|waiting(?! for step))|didn['’]t work|"
                        r"not (?:fixed|resolved)|awaiting (?:reply|response))\b", re.I)
PHONE = re.compile(r"(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?"
                   r"(?:\d[ .-]?){6,14}\d(?: *(?:x|ext\.?) *\d+)?(?!\w)", re.I)


def _mask_phone(match):
    value = match[0]
    if re.fullmatch(r"\d{3}-\d\.\d\.\d{1,3}", value):
        return value
    if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        try:
            date.fromisoformat(value)
            return value
        except ValueError:
            pass
    return "[phone]"


def _masked(text):
    return PHONE.sub(_mask_phone, re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email]", text))


def confirmed_rows(lines):
    """Read fact data rows once, preserving the original lines exactly."""
    seen = set()
    confirmed = []
    for line in lines:
        cells = line.split("|")
        if len(cells) != 8 or cells[0] or cells[-1].strip():
            raise ValueError("Invalid fact row")
        key, status = cells[1].strip(), cells[3].strip()
        if not key or key in seen or status not in ("confirmed", "unconfirmed"):
            raise ValueError("Missing or duplicate fact key or unknown status")
        seen.add(key)
        if status == "confirmed":
            confirmed.append(line)
    return confirmed


def facts(lines):
    table = [line for line in lines if line.startswith("|")]
    if (len(table) != 92 or
            table[0].replace(" ", "") != "|key|value|status|source|owner|note|" or
            table[1].replace(" ", "") != "|---|---|---|---|---|---|"):
        raise ValueError("Expected a fact sheet header and 90 data rows")
    confirmed = confirmed_rows(table[2:])
    if len(confirmed) != 82:
        raise ValueError("Expected 82 confirmed and 8 unconfirmed facts")
    return confirmed


def cited_facts(sentences, rows):
    """Snapshot only the confirmed rows referenced by this displayed reply."""
    return {ref["id"]: rows[ref["id"]] for s in sentences for ref in s["citations"]
            if ref["id"] in rows}


def flags(text):
    """Review signals only. Neither a clean scan nor a thread label proves resolution."""
    if _masked(text) != text or re.search(r"\S+@\S+", text):
        yield "contact"
    if re.search(r"(?:\$\s*99\b|99\s*(?:USD|dollars)\b|USD\s*99\b)", text, re.I | re.M):
        yield "historical price"
    expanded = re.sub(r"['’]ll\b", " will", text, flags=re.I)
    if re.search(r"\b(?:(?<!not )guaranteed|(?:we|i) (?:promise|guarantee)|"
                 r"(?:fixed|back up|resolved) by|(?:will be (?:refunded|fixed)|refund back) (?:within|in)|"
                 r"(?:we|i) will (?:refund|issue a refund|email|check|look|switch|move|add|get back)|"
                 r"you (?:will receive a refund|won['’]t lose|will not lose)|"
                 r"will definitely|nothing is lost)\b", expanded, re.I):
        yield "promise"
    if re.search(r"^\s*(?:hello|hi|hey|dear|welcome|good (?:morning|afternoon|evening))\b", text, re.I | re.M):
        yield "greeting"
    if QUOTE.search(text) or re.search(r"^(.{12,})\n\s*\1$", text, re.I | re.M):
        yield "quoted duplicate"
    if re.search(r"\b(?:internal(?: only| note| comment)|private note|staff only|"
                 r"do not share|not for customer)\b", text, re.I):
        yield "internal note"
    if UNRESOLVED.search(text):
        yield "unresolved signal"
    if re.search(r"Starter includes (?:3|three) seats", text, re.I | re.M):
        yield "review Starter seats"
    if re.search(r"trial.{0,30}14[ -]day|14[ -]days?.{0,12}trial", text, re.I | re.M):
        yield "historical trial"
    if re.search(r"unused (?:plan )?credits (?:roll|carry) over\b(?!\?)", text, re.I | re.M):
        yield "review rollover"
    if re.search(r"top[- ]?up[\s\S]*?(?:reset at renewal|expire|valid for)", text, re.I | re.M):
        yield "review top-up expiry"


def valid_section(page, heading, text):
    page = re.sub(r"^_Last updated .*_$", "", page, flags=re.M)
    page = re.sub(r"^\*\*(.+\?)\*\*$", r"## \1", page, flags=re.M)
    sections = re.split(r"^#{1,6} (.+)$", page, flags=re.M)
    bodies = [body.strip().removeprefix("Welcome. ")
              for name, body in zip(sections[1::2], sections[2::2]) if name == heading]
    if len(bodies) != 1 or not bodies[0]:
        return False
    body = _masked(bodies[0])
    return text == heading + "\n\n" + body


QUALIFIER = re.compile(r"(?:only|unless|except|if|provided|subject to|but|however|"
                       r"this applies|not|never|without|as long as)\b", re.I)


def _omitted_context(source, spans, *, question=False):
    """Flag clipped clauses and nearby qualifications for a person to check."""
    previous = 0
    for start, end in spans:
        gap = source[previous:start].strip()
        if not question and gap and previous and source[previous - 1] not in ".!?":
            return True
        previous = end
        if not gap:
            continue
        # Ignore introductions and earlier independent sentences, not conditions.
        prefix = re.split(r"(?<=[.!?])\s+", gap)[-1]
        if QUALIFIER.match(prefix):
            return True
        if question or prefix.endswith((".", "!", "?")):
            continue
        if re.search(r"\b(?:if|only|not|unless|except|never|without|subject to)\b|n['’]t\b",
                     prefix, re.I):
            return True
        if prefix.endswith(":") or re.search(r"\d+\)$", prefix):
            continue
        if not re.fullmatch(r"(?:(?:hi|hey|hello|dear) \S+|yes|yep|yeah|ok(?: so)?|and),?", prefix, re.I):
            return True
    tail = source[previous:].strip()
    return bool(tail and (QUALIFIER.match(tail) or (not question and source[previous - 1] not in ".!?")))


def _locate(turns, excerpt, customer, first=0):
    """Match each excerpt in order, without joining text across message boundaries."""
    spans = {}
    turn, offset = first, 0
    pieces = re.split(r"\n|(?<=[.!?]) +", excerpt) if customer else excerpt.splitlines()
    for piece in pieces:
        if not piece.strip():
            continue
        for index in range(turn, len(turns)):
            is_customer, source = turns[index]
            if is_customer != customer:
                continue
            start = source.find(piece, offset if turn == index else 0)
            if start >= 0:
                turn, offset = index, start + len(piece)
                spans.setdefault(index, []).append((start, offset))
                break
        else:
            return {}
    return spans


def conversation_flags(row, text):
    if row["solved"] is not True:
        yield "thread not marked solved"
    question, _, answer = text.partition("\n\n")
    if not question.strip() or not answer.strip():
        yield "empty excerpt"
        return

    turns = []
    for msg in row["messages"]:
        raw = QUOTE.split(msg["text"], maxsplit=1)[0]
        turns.append((msg["from"] == row["customer"], _masked(" ".join(raw.split()))))

    questions = _locate(turns, question, True)
    if not questions:
        yield "question mismatch"
        return
    if any(_omitted_context(turns[i][1], spans, question=True) for i, spans in questions.items()):
        yield "check question context"
    # Allow Q1, A1, Q2, A2, but never use A1 alone to answer Q2.
    replies = _locate(turns, answer, False, min(questions) + 1)
    if not replies:
        yield "answer precedes question" if _locate(turns, answer, False) else "answer mismatch"
        return
    last = max(replies)
    if last < max(questions):
        yield "unanswered follow-up"
    adjacent = {j for i in replies for j in (i - 1, i + 1)
                if 0 <= j < len(turns) and j not in replies and not turns[j][0]}
    if (any(_omitted_context(turns[i][1], spans) for i, spans in replies.items()) or
            any(QUALIFIER.match(turns[j][1]) for j in adjacent)):
        yield "check omitted context"
    if any(customer and UNRESOLVED.search(body) for customer, body in turns[last + 1:]):
        yield "check unresolved follow-up"
