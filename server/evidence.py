"""Read-only checks on existing Vesper evidence."""


import re


def confirmed_rows(lines):
    return [line for line in lines if line.startswith("|") and
            len(parts := line.split("|")) == 8 and parts[3].strip() == "confirmed"]


def facts(lines):
    lines = list(lines)
    table = [line for line in lines if line.startswith("|")]
    if len(table) != 92 or len({s.split("|")[1].strip() for s in table}) != 92:
        raise ValueError("Expected a header, separator and 90 distinct fact keys")
    rows = confirmed_rows(lines)
    excluded = [s for s in lines if s.startswith("|") and len(p := s.split("|")) == 8
                and p[3].strip() == "unconfirmed"]
    if (len(rows), len(excluded)) != (82, 8):
        raise ValueError("Expected 82 confirmed and 8 unconfirmed facts")
    return rows


def flags(text):
    """Review signals only. Neither a clean scan nor a thread label proves resolution."""
    if re.search(r"\S+@\S+|(?<!\w)(?:\+?\d[ ().-]*){6,14}\d(?!\w)",
                 re.sub(r"\b(?:\d{4}-\d\d-\d\d|\d{3}-\d\.\d\.\d{1,3})\b", "", text)):
        yield "contact"
    if re.search(r"(?:\$\s*99\b|99\s*(?:USD|dollars)\b|USD\s*99\b)", text, re.I | re.M):
        yield "historical price"
    if re.search(r"\b(?:(?<!not )guaranteed|(?:we|i) (?:promise|guarantee)|"
                 r"(?:fixed|back up|resolved) by|(?:will be (?:refunded|fixed)|refund back) within|"
                 r"(?:we|i)(?: will|['’]ll) (?:refund|email|check|look|switch|move|add|get back)|"
                 r"you (?:will receive a refund|won['’]t lose|will not lose)|"
                 r"will definitely|nothing is lost)\b", text, re.I | re.M):
        yield "promise"
    if re.search(r"^\s*(?:hello|hi|hey|dear|welcome|good (?:morning|afternoon|evening))\b", text, re.I | re.M):
        yield "greeting"
    if re.search(r"^\s*(?:>|On .+ wrote:|From:|-+ ?(?:Original Message|Forwarded))|^(.{12,})\n\1$", text, re.I | re.M):
        yield "quoted duplicate"
    if re.search(r"\b(?:internal(?: only| note| comment)|private note|staff only|do not share|not for customer)\b", text, re.I | re.M):
        yield "internal note"
    if re.search(r"\b(?:unresolved|still (?:not working|broken|fails?|waiting(?! for step))|didn['’]t work|"
                 r"not (?:fixed|resolved)|awaiting (?:reply|response))\b", text, re.I | re.M):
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
    body = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email]", bodies[0])
    return text == heading + "\n\n" + body


def conversation_flags(row, text):
    question, _, answer = text.partition("\n\n")
    for excerpt, customer in ((question, True), (answer, False)):
        messages = []
        for msg in row["messages"]:
            if (msg["from"] == row["customer"]) != customer:
                continue
            raw = re.split(r"(?im)^(?:\s*>|On .+ wrote:|From:|-+ ?(?:Original Message|Forwarded))",
                           msg["text"])[0]
            cleaned = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email]", " ".join(raw.split()))
            cleaned = re.sub(r"(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?(?:\d[ .-]?){6,14}\d(?!\w)",
                             lambda m: m[0] if re.fullmatch(r"\d{4}-\d\d-\d\d|\d{3}-\d\.\d\.\d{1,3}", m[0])
                             else "[phone]", cleaned)
            messages.append(cleaned)
        # The reviewed cards sometimes concatenate separate customer excerpts.
        remaining = " ".join(messages)
        pieces = re.split(r"\n|(?<=[.!?]) +", excerpt) if customer else excerpt.splitlines()
        if not excerpt.strip():
            yield "empty excerpt"
        for piece in pieces:
            _, found, remaining = remaining.partition(piece)
            if not found:
                yield "question mismatch" if customer else "answer mismatch"
                break
    if row["solved"] is not True:
        yield "thread not marked solved"
