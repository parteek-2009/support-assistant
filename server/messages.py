"""Save one displayed result per customer question."""
from contextlib import contextmanager
from enum import StrEnum
from uuid import uuid4

import psycopg
from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .search import connect_neon


class Stage(StrEnum):
    UNDERSTAND = "Understand"
    SEARCH = "Search"
    WRITE = "Write"
    CHECKS = "Safety checks"
    SAVE = "Save"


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
    searches = trace.get("searches", [])
    stages = {Stage.UNDERSTAND: trace["understand"]["duration_ms"]}
    costs = {Stage.UNDERSTAND: trace["understand"]["cost_usd"]}
    if searches:
        stages[Stage.SEARCH] = max(s["start_ms"] + s["duration_ms"] for s in searches)
        costs[Stage.SEARCH] = 0
    if any("duration_ms" in a for a in attempts):
        stages[Stage.WRITE] = sum(a["duration_ms"] for a in attempts)
        costs[Stage.WRITE] = sum(a["cost_usd"] for a in attempts)
    if any("check_ms" in a for a in attempts):
        stages[Stage.CHECKS] = sum(a.get("check_ms", 0) for a in attempts)
        costs[Stage.CHECKS] = 0
    return {"stages": stages, "costs": costs, "duration_ms": round(trace.get("duration_ms", 0)),
            "cost_usd": trace["cost_usd"]}


class Store:
    def __init__(self, connection=connect):
        self.connection = connection

    def save(self, question, result, trace_id, conversation=None):
        with self.connection() as db:
            save(db, question, result, trace_id, conversation)

    def read(self, message_id):
        with self.connection() as db:
            current = read(db, message_id)
            current["previous"] = previous(db, current)
            return current

    def visible(self, message_id, milliseconds):
        # The first display is the measurement. Never replace it on a later visit.
        with self.connection() as db:
            row = db.execute("""
                UPDATE messages SET attempts = jsonb_set(attempts, '{0,wait_ms}', to_jsonb(%s::int))
                WHERE id = %s AND role = 'assistant' AND attempts->0->'wait_ms' IS NULL
                RETURNING attempts->0->>'trace_id'
            """, (milliseconds, message_id)).fetchone()
            return row[0] if row else None

    def missing_trace(self, message_id):
        with self.connection() as db:
            db.execute("""
                UPDATE messages SET attempts = attempts #- '{0,trace_id}'
                WHERE id = %s AND role = 'assistant'
            """, (message_id,))

    def search(self, query):
        with self.connection() as db:
            rows = db.execute("""
                SELECT c.id, c.title, latest.id, c.solved
                FROM conversations c
                CROSS JOIN LATERAL (
                    SELECT id FROM messages WHERE conversation_id = c.id AND role = 'assistant'
                    ORDER BY turn_number DESC LIMIT 1
                ) latest
                WHERE strpos(lower(c.title), lower(%s)) > 0 OR EXISTS (
                    SELECT 1 FROM messages WHERE conversation_id = c.id AND role = 'customer'
                    AND strpos(lower(text), lower(%s)) > 0
                )
                ORDER BY c.updated_at DESC, c.id
            """, (query, query))
            return [{"id": uid, "title": title, "message_id": mid, "solved": solved}
                    for uid, title, mid, solved in rows]

    def activity(self, start, end):
        with self.connection() as db:
            count, average, rated, positive = db.execute("""
                SELECT count(*), avg((m.attempts->0->>'wait_ms')::float),
                       count(f.rating), count(*) FILTER (WHERE f.rating = 'up')
                FROM messages m LEFT JOIN feedback f ON m.id = f.message_id AND f.type = 'rating'
                WHERE m.role = 'assistant' AND jsonb_array_length(m.citations) > 0
                  AND m.created_at >= %s AND m.created_at < %s
            """, (start, end)).fetchone()
        return {"drafts": count, "average_ms": average, "rated": rated, "positive": positive}

    def set_solved(self, conversation, solved):
        with self.connection() as db:
            if not db.execute("UPDATE conversations SET solved = %s WHERE id = %s",
                              (solved, conversation)).rowcount:
                raise HTTPException(404, "Conversation unavailable.")

    def history(self, conversation):
        with self.connection() as db:
            rows = db.execute("""
                SELECT q.text, m.final_text
                FROM messages q JOIN messages m USING (conversation_id, turn_number)
                WHERE q.conversation_id = %s AND q.role = 'customer' AND m.role = 'assistant'
                ORDER BY q.turn_number
            """, (conversation,))
            history = [{"thread": conversation, "question": question, "final_reply": final}
                       for question, final in rows]
            if not history:
                raise HTTPException(404, "Conversation unavailable.")
            return history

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

    def comment(self, message_id, text, version, request_id=None):
        with self.connection() as db:
            trace_id, has_reply = lock_draft(db, message_id, allow_failed=True)
            current = review(db, message_id)
            if request_id:
                prior = db.execute("SELECT message_id, feedback_text FROM feedback WHERE id = %s",
                                   (request_id,)).fetchone()
                if prior:
                    if prior != (message_id, text) or version != current["version"]:
                        raise HTTPException(409, "Review changed.")
                    return current, None
            add_feedback(db, message_id, current, text, version, request_id)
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


def add_feedback(db, message_id, current, text, version, request_id=None):
    if version != current["version"]:
        raise HTTPException(409, "The rating changed. Review it again.")
    reason = current["rating"] == "down" and not current["reason"]
    db.execute("""
        INSERT INTO feedback (id, message_id, type, feedback_text, created_at)
        VALUES (%s, %s, %s, %s, clock_timestamp())
    """, (request_id or uuid4(), message_id, "reason" if reason else "comment", text))
    if reason:
        current["reason"] = text
    else:
        current["comments"].append(text)


def save(db, question, result, trace_id, conversation):
    reply = result.get("reply", {})
    sentences = reply.get("sentences", [])
    text = " ".join(s["text"] for s in sentences)
    failure = result.get("failure", {})
    totals = result["timing"]
    displayed = {"trace_id": trace_id, "confidence": reply.get("confidence"),
                 "facts": result.get("facts", {}), "stages": totals["stages"], "costs": totals["costs"]}
    if conversation is None:
        conversation, title, solved = db.execute("""
            INSERT INTO conversations (title) VALUES (%s) RETURNING id, title, solved
        """, (question[:60],)).fetchone()
    else:
        # Serialize appends on this conversation before allocating the next turn.
        row = db.execute("""
            UPDATE conversations SET updated_at = clock_timestamp() WHERE id = %s
            RETURNING title, solved
        """, (conversation,)).fetchone()
        if not row:
            raise HTTPException(404, "Conversation unavailable.")
        title, solved = row
    created, = db.execute("""
        WITH customer AS (
            INSERT INTO messages (conversation_id, turn_number, role, text)
            SELECT %s, coalesce(max(turn_number), 0) + 1, 'customer', %s
            FROM messages WHERE conversation_id = %s
            RETURNING conversation_id, turn_number, created_at
        )
        INSERT INTO messages (id, conversation_id, turn_number, role, text, questions, citations,
                              attempts, cost_usd, duration_ms, private_note, created_at)
        SELECT %s, conversation_id, turn_number, 'assistant', %s, %s, %s, %s, %s, %s, %s, created_at
        FROM customer RETURNING created_at
    """, (conversation, question, conversation, result["id"], failure.get("text", text or None),
          Jsonb(result["issues"]), Jsonb(sentences), Jsonb([displayed]),
          totals["cost_usd"], totals["duration_ms"], failure.get("reason", result.get("correction")))).fetchone()
    result.update(conversation_id=str(conversation), title=title, solved=solved,
                  created_at=created, message=question)


def read(db, message_id):
    row = db.execute("""
        SELECT q.text, m.questions, m.citations, m.attempts, m.final_text, m.private_note, m.text,
               m.duration_ms, m.cost_usd, m.done_at, m.conversation_id, c.title, q.created_at,
               m.turn_number, c.solved,
               (SELECT id FROM messages WHERE conversation_id = m.conversation_id
                AND role = 'assistant' ORDER BY turn_number DESC LIMIT 1)
        FROM messages m JOIN messages q ON q.conversation_id = m.conversation_id
                                       AND q.turn_number = m.turn_number
        JOIN conversations c ON c.id = m.conversation_id
        WHERE m.id = %s AND m.role = 'assistant' AND q.role = 'customer'
    """, (message_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Message unavailable.")
    (question, issues, sentences, attempts, final, note, original, duration, cost,
     saved_at, conversation, title, created, turn, solved, latest_id) = row
    result = {"id": str(message_id), "conversation_id": str(conversation), "message": question, "issues": issues,
              "title": title, "created_at": created, "turn_number": turn, "solved": solved,
              "latest_id": str(latest_id), "final_text": final, "done_at": saved_at}
    result["tracking_missing"] = not attempts[0].get("trace_id")
    result["timing"] = {"stages": attempts[0]["stages"], "costs": attempts[0].get("costs", {}),
                        "duration_ms": duration, "cost_usd": cost, "wait_ms": attempts[0].get("wait_ms")}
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


def previous(db, current):
    if current["turn_number"] == 1:
        return []
    rows = db.execute("""
        SELECT m.id, q.text, q.created_at, m.final_text, m.done_at, m.private_note,
               CASE WHEN m.citations = '[]' AND m.private_note IS NOT NULL THEN m.text END,
               ARRAY(SELECT issue - 'cards' FROM jsonb_array_elements(m.questions) AS issue)
        FROM messages q JOIN messages m USING (conversation_id, turn_number)
        WHERE q.conversation_id = %s AND q.turn_number < %s
          AND q.role = 'customer' AND m.role = 'assistant'
        ORDER BY q.turn_number
    """, (current["conversation_id"], current["turn_number"]))
    past = []
    latest_saved = None
    for uid, question, created, final, done, note, failure, issues in rows:
        item = {"id": str(uid), "message": question, "created_at": created, "issues": issues,
                "final_text": final, "done_at": done}
        if failure is not None:
            item["failure"] = {"text": failure, "reason": note, "confidence": "Not sure"}
        elif note:
            item["correction"] = note
        if done:
            latest_saved = len(past)
        past.append(item)
    # Only the newest saved reply needs the original evidence and review.
    if not current["done_at"] and latest_saved is not None:
        past[latest_saved] = read(db, past[latest_saved]["id"])
    return past
