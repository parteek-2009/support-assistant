import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from .auth import router, signed_in
from .embeddings import load_model

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.embeddings = load_model()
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


@app.get("/{path:path}")
def workspace(path: str):
    response = FileResponse(DIST / "index.html")
    if path == "" and os.getenv("RAILWAY_DEPLOYMENT_ID"):
        response.headers["X-Vesper-Build"] = os.environ["RAILWAY_DEPLOYMENT_ID"]
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    return Response(status_code=422)
