import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .auth import router, signed_in
from .embeddings import load_model
from .search import SearchUnavailable, search
from .tracing import export, trace_client
from .understand import understand

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.embeddings = load_model()
    app.state.tracing = trace_client()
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


@app.post("/api/draft")
def draft(data: DraftRequest, request: Request):
    started = perf_counter()
    trace = {"input": {"message_chars": len(data.message)}}
    try:
        issues, usage = understand(data.message)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        export(request.app.state.tracing, {**trace, "error": "understand"})
        raise HTTPException(502, "Unable to understand the message.") from None
    usage["duration_ms"] = (perf_counter() - started) * 1000
    trace.update(understand=usage, cost_usd=usage["cost_usd"], output={"issues": issues})
    trace["searches"] = []
    visible = []
    for issue in issues:
        if issue["label"] != "kb":
            visible.append(issue)
            continue
        try:
            result = search(issue["query"], request.app.state.embeddings)
        except SearchUnavailable:
            trace.update(error="search", duration_ms=(perf_counter() - started) * 1000)
            export(request.app.state.tracing, trace)
            raise HTTPException(503, "Full search is unavailable.") from None
        trace["searches"].append({"query": issue["query"], **result})
        visible.append({"label": "kb", "cards": [
            {"id": card["id"], "text": card["text"]} for card in result["cards"]]})
    trace["duration_ms"] = (perf_counter() - started) * 1000
    export(request.app.state.tracing, trace)
    return {"issues": visible}


@app.get("/{path:path}")
def workspace(path: str):
    response = FileResponse(DIST / "index.html")
    if path == "" and os.getenv("RAILWAY_DEPLOYMENT_ID"):
        response.headers["X-Vesper-Build"] = os.environ["RAILWAY_DEPLOYMENT_ID"]
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    return Response(status_code=422)
