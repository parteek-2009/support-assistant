import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import messages
from .auth import router, signed_in
from .draft import confirmed, write
from .embeddings import load_model
from .evidence import cited_facts
from .search import SearchUnavailable, search_queries
from .tracing import export, failed_comment, score, trace_client
from .understand import thread_history, understand

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.embeddings = load_model()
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


@app.post("/api/draft")
def draft(data: DraftRequest, request: Request):
    started = perf_counter()
    store = request.app.state.messages
    thread = data.conversation_id
    history = store.history(thread) if thread else []
    trace = {}
    try:
        result = generate_reply(data.message, request.app.state.embeddings, trace,
                                thread=thread, history=history)
    finally:
        trace["duration_ms"] = (perf_counter() - started) * 1000
        trace_id = export(request.app.state.tracing, trace)
    result["id"] = str(uuid4())
    result["timing"] = messages.timing(trace)
    if "reply" in result and trace["searches"]:
        result["facts"] = cited_facts(result["reply"]["sentences"], confirmed())
    store.save(data.message, result, trace_id, thread)
    return result


@app.get("/api/messages/{message_id}")
def get_message(message_id: UUID, request: Request):
    return request.app.state.messages.read(message_id)


class ConversationSearch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(max_length=32000)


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
    review, trace_id = request.app.state.messages.comment(message_id, data.text, data.version)
    if trace_id:
        failed_comment(request.app.state.tracing, trace_id, data.text)
    return review


@app.post("/api/messages/{message_id}/done")
def done(message_id: UUID, data: FinalReply, request: Request):
    saved, trace_id = request.app.state.messages.done(message_id, data.text, data.comment.strip(), data.version)
    score(request.app.state.tracing, trace_id, saved)
    return saved


def generate_reply(message, model, trace, *, thread=None, history=()):
    started = perf_counter()
    trace["input"] = {"message_chars": len(message)}
    try:
        issues, usage = understand(message, thread=thread, history=history)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        trace["error"] = "understand"
        raise HTTPException(502, "Unable to understand the message.") from None
    usage["duration_ms"] = (perf_counter() - started) * 1000
    trace.update(understand=usage, cost_usd=usage["cost_usd"], output={"issues": issues})
    queries = [issue["query"] for issue in issues if issue["label"] == "kb"]
    try:
        trace["searches"] = search_queries(queries, model)
    except SearchUnavailable:
        trace["error"] = "search"
        raise HTTPException(503, "Full search is unavailable.") from None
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
        response.update(write(message, thread_history(thread, history), issues, visible, trace))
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
