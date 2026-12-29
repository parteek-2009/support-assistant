import os
from collections import deque
from secrets import compare_digest, token_urlsafe
from time import monotonic

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, SecretStr

router = APIRouter()
COOKIE = "__Host-vesper"
LIFETIME = 8 * 3600
# One Railway process. A restart signs everyone out.
failures: deque[float] = deque()
sessions: dict[str, float] = {}


class Login(BaseModel):
    passcode: SecretStr


def signed_in(request: Request) -> bool:
    return sessions.get(request.cookies.get(COOKIE, ""), 0) > monotonic()


@router.post("/login", status_code=204)
async def login(data: Login, response: Response):
    now = monotonic()
    while failures and failures[0] <= now - 60:
        failures.popleft()
    if len(failures) >= 8:
        raise HTTPException(429, "Try again in a minute")
    expected = os.environ.get("VESPER_PASSCODE")
    if not expected or not compare_digest(data.passcode.get_secret_value().encode(), expected.encode()):
        failures.append(now)
        raise HTTPException(401, "Wrong passcode")

    failures.clear()
    for key, expiry in list(sessions.items()):
        if expiry <= now:
            del sessions[key]
    token = token_urlsafe()
    sessions[token] = now + LIFETIME
    response.set_cookie(COOKIE, token, max_age=LIFETIME, secure=True, httponly=True, samesite="strict")


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get(COOKIE, ""), None)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")
