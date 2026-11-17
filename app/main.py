<<<<<<< HEAD
import logging

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
=======
from fastapi import FastAPI, HTTPException, status
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
from google.genai import errors

from app.agent import triage_message
from app.config import settings
from app.models import HealthResponse, TriageDecision, TriageRequest
<<<<<<< HEAD
from app.security import SlidingWindowLimiter, token_is_valid

logger = logging.getLogger("safecare.api")
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66

app = FastAPI(
    title="SafeCare Agent API",
    description="LLM-based care-navigation backend for the Phase 2 course prototype.",
<<<<<<< HEAD
    version="0.4.0",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

limiter = SlidingWindowLimiter(
    settings.rate_limit_requests,
    settings.rate_limit_window_seconds,
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",  # responses contain health information
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


def enforce_rate_limit(request: Request) -> None:
    # request.client is the direct peer. X-Forwarded-For is deliberately NOT trusted
    # because a client can forge it; configure the reverse proxy to enforce limits
    # per real client IP when deployed behind one.
    client = request.client.host if request.client else "unknown"
    if not limiter.allow(client):
        logger.warning("rate limit exceeded for %s", client)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait and try again.",
            headers={"Retry-After": str(settings.rate_limit_window_seconds)},
        )


def require_api_token(x_api_key: str | None = Header(default=None)) -> None:
    if not token_is_valid(x_api_key, settings.api_token):
        logger.warning("rejected request with missing or invalid API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

=======
    version="0.3.0",
)

>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66

@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(mode="demo" if settings.demo_mode else "llm")


<<<<<<< HEAD
# Plain `def` (not `async def`): the Gemini SDK call is blocking, and FastAPI runs
# sync endpoints in a thread pool so one slow model call cannot stall every request.
@app.post(
    "/api/triage",
    response_model=TriageDecision,
    dependencies=[Depends(enforce_rate_limit), Depends(require_api_token)],
)
def triage(payload: TriageRequest) -> TriageDecision:
    try:
        return triage_message(payload.message, payload.conversation)
    except RuntimeError:
        # Details (e.g. a missing key) are logged server-side, never returned to clients.
        logger.exception("triage backend unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The service is temporarily unavailable.",
        ) from None
    except (errors.APIError, TypeError, ValueError):
        logger.exception("model call or validation failed")
=======
@app.post("/api/triage", response_model=TriageDecision)
async def triage(payload: TriageRequest) -> TriageDecision:
    try:
        return triage_message(payload.message, payload.conversation)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from None
    except (errors.APIError, TypeError, ValueError):
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The model could not complete this request. Please try again.",
        ) from None
