import os
import secrets
import subprocess
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader

from src import service
from src.domain import PROFILES, Failure, Limits, Result, Script, TimeoutExceeded
from src.runner import execute

app = FastAPI(title="AgentBox", version="0.2.0", docs_url=None, redoc_url=None)
header = APIKeyHeader(name="X-API-Key", auto_error=False)


@app.middleware("http")
async def authorize(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if not request.url.path.startswith("/v1/"):
        return await call_next(request)
    key = request.headers.get("X-API-Key")
    expected = os.getenv("API_KEY")
    if not key or not expected or not secrets.compare_digest(key.encode(), expected.encode()):
        return JSONResponse({"detail": "Invalid key"}, status_code=401)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    field = exc.errors()[0]["loc"][-1]
    detail = f"Invalid field: {field}" if field in Script.model_fields else "Invalid request body"
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health", responses={503: {"model": Failure, "description": "Docker unavailable"}})
def health() -> dict[str, str]:
    try:
        subprocess.run(
            ["docker", "version", "--format", "{{.Server.Version}}"],
            check=True,
            capture_output=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(503, "Docker unavailable") from exc
    return {"status": "ok"}


@app.get(
    "/v1/profiles",
    dependencies=[Security(header)],
    responses={401: {"model": Failure, "description": "Invalid key"}},
)
def profiles() -> dict[str, Limits]:
    return {str(k): v for k, v in PROFILES.items()}


@app.post(
    "/v1/execute",
    dependencies=[Security(header)],
    responses={
        401: {"model": Failure, "description": "Invalid key"},
        422: {"model": Failure, "description": "Invalid program or profile"},
        429: {"model": Failure, "description": "Busy"},
        503: {"model": Failure, "description": "Audit unavailable"},
    },
)
def launch(body: Script) -> Result:
    try:
        return service.run(body, Path(os.getenv("AUDIT_FILE", "audit.jsonl")), execute)
    except TimeoutExceeded as exc:
        raise HTTPException(422, "Timeout exceeds profile limit") from exc
    except service.Busy as exc:
        raise HTTPException(429, "Busy") from exc
    except OSError as exc:
        raise HTTPException(503, "Audit unavailable") from exc
