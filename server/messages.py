"""Save one displayed result per customer question."""
from contextlib import contextmanager
from uuid import uuid4

import psycopg
from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .search import connect_neon


@contextmanager
def connect():
    try:
        with connect_neon() as db:
            db.read_only = False
            yield db
    except (psycopg.Error, KeyError):
        raise HTTPException(503, "Message storage unavailable.") from None


def timing(trace):
    """Completed stages only. Overlapping searches share one wall-clock interval."""
    attempts = trace.get("attempts", [])
    searches = trace["searches"]
    stages = {"Understand": trace["understand"]["duration_ms"]}
    if searches:
        stages["Search"] = max(s["start_ms"] + s["duration_ms"] for s in searches)
    if any("message" in a for a in attempts):
        stages["Write"] = sum(a["duration_ms"] for a in attempts)
    if attempts:
        stages["Safety checks"] = sum(a["check_ms"] for a in attempts)
    return {"stages": stages, "duration_ms": round(trace["duration_ms"]), "cost_usd": trace["cost_usd"]}


class Store:
    def __init__(self, connection=connect):
        self.connection = connection

    def save(self, question, result, trace_id):
        with self.connection() as db:
            save(db, question, result, trace_id)

    def read(self, message_id):
        with self.connection() as db:
            return read(db, message_id)

    def rate(self, message_id, rating):
        with self.connection() as db:
            lock_draft(db, message_id)
            current = review(db, message_id)
            if current["rating"] == rating:
                return current
            if current["reason"]:
                db.execute("UPDATE feedback SET type = 'comment' WHERE message_id = %s AND type = 'reason'",
                           (message_id,))
            # A new rating gets a fresh ID. A delayed request from an earlier
            # selection cannot provide a reason or finalise this one.
            if current["rating"]:
                db.execute("UPDATE feedback SET id = %s, rating = %s WHERE id = %s",
                           (uuid4(), rating, current["version"]))
            else:
                db.execute("INSERT INTO feedback (message_id, type, rating) VALUES (%s, 'rating', %s)",
                           (message_id, rating))
            return review(db, message_id)

    def comment(self, message_id, text, version):
        with self.connection() as db:
            trace_id, has_reply = lock_draft(db, message_id, allow_failed=True)
            current = review(db, message_id)
            add_feedback(db, message_id, current, text, version)
        # Only failed drafts have no Done step to attach the feedback.
        return current, None if has_reply else trace_id

    def done(self, message_id, text, comment, version):
        with self.connection() as db:
            trace_id, _ = lock_draft(db, message_id)
            current = review(db, message_id)
            if not current["rating"] or current["version"] != version:
                raise HTTPException(422, "Rate this draft first.")
            if comment:
                add_feedback(db, message_id, current, comment, version)
            if current["rating"] == "down" and not current["reason"]:
                raise HTTPException(422, "Add a new reason in private chat.")
            saved_at, = db.execute("""
                UPDATE messages SET final_text = %s, done_at = clock_timestamp()
                WHERE id = %s RETURNING done_at
            """, (text, message_id)).fetchone()
        return {"final_text": text, "done_at": saved_at, "review": current}, trace_id


def lock_draft(db, message_id, *, allow_failed=False):
    row = db.execute("""
        SELECT attempts->0->>'trace_id', jsonb_array_length(citations) > 0, private_note IS NOT NULL
        FROM messages WHERE id = %s AND role = 'assistant' AND done_at IS NULL FOR UPDATE
    """, (message_id,)).fetchone()
    if not row:
        raise HTTPException(409, "This reply is unavailable for review.")
    trace_id, has_reply, has_reason = row
    if not has_reply and not (allow_failed and has_reason):
        raise HTTPException(409, "This reply is unavailable for review.")
    return trace_id, has_reply


def review(db, message_id):
    rows = db.execute("""
        SELECT id, type, rating, feedback_text FROM feedback WHERE message_id = %s
        ORDER BY created_at, id
    """, (message_id,))
    current = {"comments": [], "rating": None, "version": None, "reason": None}
    for uid, kind, rating, text in rows:
        if kind == "rating":
            current.update(rating=rating, version=uid)
        elif kind == "reason":
            current["reason"] = text
        elif kind == "comment":
            current["comments"].append(text)
    return current


def add_feedback(db, message_id, current, text, version):
    if version != current["version"]:
        raise HTTPException(409, "The rating changed. Review it again.")
    reason = current["rating"] == "down" and not current["reason"]
    db.execute("""
        INSERT INTO feedback (message_id, type, feedback_text, created_at)
        VALUES (%s, %s, %s, clock_timestamp())
    """, (message_id, "reason" if reason else "comment", text))
    if reason:
        current["reason"] = text
    else:
        current["comments"].append(text)


def save(db, question, result, trace_id):
    conversation = uuid4()
    reply = result.get("reply", {})
    sentences = reply.get("sentences", [])
    text = " ".join(s["text"] for s in sentences)
    failure = result.get("failure", {})
    totals = result["timing"]
    displayed = {"trace_id": trace_id, "confidence": reply.get("confidence"),
                 "facts": result.get("facts", {}), "stages": totals["stages"]}
    db.execute("""
        WITH new_thread AS (
            INSERT INTO conversations (id, title) VALUES (%s, %s) RETURNING id
        ), customer AS (
            INSERT INTO messages (conversation_id, role, text)
            SELECT id, 'customer', %s FROM new_thread RETURNING conversation_id
        )
        INSERT INTO messages (id, conversation_id, role, text, questions, citations,
                              attempts, cost_usd, duration_ms, private_note)
        SELECT %s, conversation_id, 'assistant', %s, %s, %s, %s, %s, %s, %s FROM customer
    """, (conversation, question[:60], question, result["id"], failure.get("text", text or None),
          Jsonb(result["issues"]), Jsonb(sentences), Jsonb([displayed]),
          totals["cost_usd"], totals["duration_ms"], failure.get("reason", result.get("correction"))))


def read(db, message_id):
    row = db.execute("""
        SELECT q.text, m.questions, m.citations, m.attempts, m.final_text, m.private_note, m.text,
               m.duration_ms, m.cost_usd, m.done_at
        FROM messages m JOIN messages q ON q.conversation_id = m.conversation_id
        WHERE m.id = %s AND m.role = 'assistant' AND q.role = 'customer'
    """, (message_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Message unavailable.")
    question, issues, sentences, attempts, final, note, original, duration, cost, saved_at = row
    result = {"id": str(message_id), "message": question, "issues": issues,
              "final_text": final, "done_at": saved_at}
    result["timing"] = {"stages": attempts[0]["stages"], "duration_ms": duration, "cost_usd": cost}
    if sentences or note:
        result["review"] = review(db, message_id)
    if sentences:
        result["facts"] = attempts[0]["facts"]
        if note:
            result["correction"] = note
        result["reply"] = {"sentences": sentences}
        if confidence := attempts[0]["confidence"]:
            result["reply"]["confidence"] = confidence
    elif note:
        result["failure"] = {"text": original, "reason": note, "confidence": "Not sure"}
    return result
