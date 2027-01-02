import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from time import monotonic, perf_counter
from typing import Literal
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from . import messages
from .auth import COOKIE, router, sessions, signed_in
from .draft import confirmed, write
from .embeddings import load_model
from .evidence import cited_facts
from .search import SearchUnavailable, search_queries
from .tracing import delivered, export, failed_comment, score, trace_client
from .understand import thread_history, understand

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.embeddings = load_model()
    except Exception:
        app.state.embeddings = None
    app.state.tracing = trace_client()
    app.state.messages = messages.Store()
    yield


app = FastAPI(openapi_url=None, lifespan=lifespan)
app.include_router(router)
app.mount("/assets", StaticFiles(directory=DIST / "assets", check_dir=False))


@app.middleware("http")
async def protect(request: Request, call_next):
    path = request.url.path
    logout = request.method == "POST" and path == "/logout"
    if logout or path in ("/login", "/mark.svg") or path.startswith("/assets/") or signed_in(request):
        response = await call_next(request)
        if logout:
            with runs_lock:
                discard_expired()
    else:
        response = RedirectResponse("/login", status_code=303)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/mark.svg")
def mark():
    return FileResponse(DIST / "mark.svg")


class DraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=32000)
    conversation_id: UUID | None = None
    live: bool = False
    request_id: UUID | None = None
    resume: bool = False


class Run:
    """A suspended pipeline on our single worker. Never accept evidence from a retry."""
    def __init__(self, data, state):
        self.data = data
        self.events = draft_events(data, state)
        self.lock = Lock()


runs = {}
runs_lock = Lock()


def discard_expired():
    now = monotonic()
    for key in list(runs):
        if sessions.get(key[0], 0) <= now:
            del runs[key]


def saved_draft(store, uid, data):
    try:
        saved = store.read(uid)
    except HTTPException as error:
        if error.status_code == 404:
            return None
        raise
    different_thread = data.conversation_id and str(data.conversation_id) != saved["conversation_id"]
    if saved["message"] != data.message or different_thread:
        raise HTTPException(409, "Draft changed.")
    return saved


@app.post("/api/draft")
def draft(data: DraftRequest, request: Request):
    state = request.app.state
    if not data.live:
        return finish(draft_events(data, state))
    key = (request.cookies[COOKIE], data.request_id or uuid4())
    with runs_lock:
        discard_expired()
        if key not in runs and not data.resume:
            if sum(item is not None for item in runs.values()) >= 64:
                raise HTTPException(503, "Too many unfinished drafts.")
            runs[key] = Run(data, state)
        run = runs.get(key)
    if run is None:
        saved = saved_draft(state.messages, key[1], data)
        if saved is None:
            raise HTTPException(409, "No saved draft or active step.")
        return Response(json.dumps({"result": jsonable_encoder(saved)}) + "\n",
                        media_type="application/x-ndjson")
    if (run.data.message, run.data.conversation_id) != (data.message, data.conversation_id):
        raise HTTPException(409, "Draft changed.")
    return StreamingResponse(lines(key, run), media_type="application/x-ndjson")


def lines(key, run):
    if not run.lock.acquire(blocking=False):
        yield json.dumps({"detail": "Draft still running."}) + "\n"
        return
    try:
        while True:
            try:
                event = next(run.events)
            except (StopIteration, HTTPException) as end:
                with runs_lock:
                    if isinstance(end, StopIteration) and key in runs:
                        runs[key] = None  # Committed. Recover via Neon if the response was lost.
                    else:
                        runs.pop(key, None)
                event = ({"detail": end.detail} if isinstance(end, HTTPException)
                         else {"result": jsonable_encoder(end.value)})
                yield json.dumps(event) + "\n"
                return
            yield json.dumps(event) + "\n"
            if "failed" in event:
                return
    finally:
        run.lock.release()


def finish(events):
    """Non-streaming callers use the same pipeline."""
    while True:
        try:
            event = next(events)
            if "failed" in event:
                raise HTTPException(502, event["detail"])
        except StopIteration as end:
            return end.value


def draft_events(data, state):
    started = perf_counter()
    store = state.messages
    thread = data.conversation_id
    history = store.history(thread) if thread else []
    history_ms = (perf_counter() - started) * 1000 if thread else 0
    trace = {}
    try:
        result = yield from reply_events(data.message, state.embeddings, trace, thread, history,
                                         state if data.live else None)
    except HTTPException:
        trace["duration_ms"] = (perf_counter() - started) * 1000
        export(state.tracing, trace)
        raise
    trace["duration_ms"] = (perf_counter() - started) * 1000
    exporting = perf_counter()
    trace_id = export(state.tracing, trace, confirm=not data.live)
    trace_ms = (perf_counter() - exporting) * 1000
    result["tracking_missing"] = not trace_id
    result["id"] = str(data.request_id if data.live and data.request_id else uuid4())
    result["timing"] = messages.timing(trace)
    if "reply" in result and trace["searches"]:
        result["facts"] = cited_facts(result["reply"]["sentences"], confirmed())
    while True:
        try:
            saving = perf_counter()
            store.save(data.message, result, trace_id, thread)
            result["timing"]["breakdown_ms"] = {
                "history": history_ms, "trace": trace_ms, "save": (perf_counter() - saving) * 1000,
                "searches": [s["breakdown_ms"] for s in trace["searches"]],
            }
            break
        except HTTPException as error:
            if not data.live or error.status_code != 503:
                raise
            yield {"failed": "Save", "stage": "Save", "timing": result["timing"],
                   "detail": "Could not save this draft. Your message is still here."}
            # Only a confirmed absence allows another insert.
            while True:
                try:
                    saved = saved_draft(store, UUID(result["id"]), data)
                except HTTPException as lookup:
                    if lookup.status_code != 503:
                        raise
                    yield {"failed": "Save", "detail": "Could not confirm this save."}
                    continue
                if saved is not None:
                    return saved
                break
    return result


@app.get("/api/messages/{message_id}")
def get_message(message_id: UUID, request: Request):
    return request.app.state.messages.read(message_id)


class BrowserWait(BaseModel):
    milliseconds: int = Field(strict=True, ge=0, le=2147483647)


@app.put("/api/messages/{message_id}/wait")
def visible(message_id: UUID, data: BrowserWait, request: Request):
    state = request.app.state
    trace_id = state.messages.visible(message_id, data.milliseconds)
    if trace_id and not delivered(state.tracing, trace_id):
        state.messages.missing_trace(message_id)
        return {"tracking_missing": True}
    return {}


class ConversationSearch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(max_length=32000)


class Day(BaseModel):
    start: AwareDatetime
    end: AwareDatetime


@app.post("/api/activity")
def activity(day: Day, request: Request):
    return request.app.state.messages.activity(day.start, day.end)


@app.post("/api/conversations/search")
def conversations(data: ConversationSearch, request: Request):
    return request.app.state.messages.search(data.query)


class Resolution(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    solved: bool


@app.put("/api/conversations/{conversation_id}/solved")
def resolution(conversation_id: UUID, data: Resolution, request: Request):
    request.app.state.messages.set_solved(conversation_id, data.solved)
    return data


class Comment(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=32000)
    version: UUID | None = None
    request_id: UUID | None = None


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: Literal["up", "down"]


class FinalReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(pattern=r"\S", max_length=32000)
    version: UUID
    comment: str = Field(default="", max_length=32000)


@app.post("/api/messages/{message_id}/rating")
def rate(message_id: UUID, data: Rating, request: Request):
    return request.app.state.messages.rate(message_id, data.rating)


@app.post("/api/messages/{message_id}/comment")
def comment(message_id: UUID, data: Comment, request: Request):
    review, trace_id = request.app.state.messages.comment(message_id, data.text, data.version, data.request_id)
    if trace_id:
        failed_comment(request.app.state.tracing, trace_id, data.text)
    return review


@app.post("/api/messages/{message_id}/done")
def done(message_id: UUID, data: FinalReply, request: Request):
    saved, trace_id = request.app.state.messages.done(message_id, data.text, data.comment.strip(), data.version)
    if not score(request.app.state.tracing, trace_id, saved):
        saved["tracking_missing"] = True
    return saved


def generate_reply(message, model, trace, *, thread=None, history=()):
    return finish(reply_events(message, model, trace, thread, history))


embedding_lock = Lock()


def reply_events(message, model, trace, thread, history, live=None):
    trace["input"] = {"message_chars": len(message)}
    usage = {}
    while True:
        yield {"stage": "Understand"}
        started = perf_counter()
        try:
            issues, usage = understand(message, thread=thread, history=history, usage=usage)
            break
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            if not live:
                trace["error"] = "understand"
                raise HTTPException(502, "Unable to understand the message.") from None
            usage["duration_ms"] = usage.get("duration_ms", 0) + (perf_counter() - started) * 1000
            yield {"failed": "Understand", "detail": "Unable to understand the message."}
    usage["duration_ms"] = usage.get("duration_ms", 0) + (perf_counter() - started) * 1000
    trace.update(understand=usage, cost_usd=usage["cost_usd"], output={"issues": issues})
    queries = [issue["query"] for issue in issues if issue["label"] == "kb"]
    trace["searches"] = []
    while queries:
        yield {"stage": "Search", "timing": messages.timing(trace)}
        try:
            if model is None:
                raise SearchUnavailable()
            trace["searches"] = search_queries(queries, model)
            break
        except SearchUnavailable:
            if not live:
                trace["error"] = "search"
                raise HTTPException(503, "Full search is unavailable.") from None
            yield {"failed": "Search", "detail": "Full search is unavailable."}
            if model is None:
                with embedding_lock:
                    if live.embeddings is None:
                        try:
                            live.embeddings = load_model()
                        except Exception:
                            continue
                    model = live.embeddings
    results = iter(trace["searches"])
    visible = []
    for issue in issues:
        if issue["label"] == "kb":
            cards = [{"id": card["id"], "text": card["text"]} for card in next(results)["cards"]]
            visible.append({"label": "kb", "cards": cards})
        else:
            visible.append(issue)
    response = {"issues": visible}
    try:
        written = yield from write(message, thread_history(thread, history), issues, visible, trace)
        response.update(written)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        trace["error"] = "write"
        raise HTTPException(502, "Unable to write the reply.") from None
    return response


@app.get("/{path:path}")
def workspace(path: str):
    response = FileResponse(DIST / "index.html")
    if path == "" and os.getenv("RAILWAY_DEPLOYMENT_ID"):
        response.headers["X-Vesper-Build"] = os.environ["RAILWAY_DEPLOYMENT_ID"]
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    return Response(status_code=422)
