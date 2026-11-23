import logging

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors

from app.agent import triage_message
from app.config import settings
from app.models import HealthResponse, TriageDecision, TriageRequest
from app.security import SlidingWindowLimiter, client_ip, token_is_valid

logger = logging.getLogger("safecare.api")

app = FastAPI(
    title="SafeCare Agent API",
    description="LLM-based care-navigation backend for the Phase 2 course prototype.",
    version="0.4.0",
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

# CORS: only the configured frontend origin(s) may call the API from a browser.
# "*" is never accepted (config.py drops it). Credentials are not used.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
    max_age=600,
)

limiter = SlidingWindowLimiter(
    settings.rate_limit_requests,
    settings.rate_limit_window_seconds,
)
GLOBAL_KEY = "__global__"
global_limiter = SlidingWindowLimiter(
    settings.global_rate_limit_requests,
    settings.rate_limit_window_seconds,
)

if not settings.api_token:
    logger.warning(
        "SAFECARE_API_TOKEN is not set: /api/triage is open to anyone who can reach it. "
        "Rate limits are the only abuse control."
    )

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",  # responses contain health information
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}
# The API only serves JSON, so it never needs to load scripts, styles or frames.
# /docs is excluded because Swagger UI loads assets from a CDN.
API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    if not request.url.path.startswith(("/docs", "/openapi.json")):
        response.headers.setdefault("Content-Security-Policy", API_CSP)
    return response


def _too_many() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many requests. Please wait and try again.",
        headers={"Retry-After": str(settings.rate_limit_window_seconds)},
    )


def enforce_rate_limit(request: Request) -> None:
    """Per-client limit. X-Forwarded-For is honoured ONLY from our own proxies.

    Behind a reverse proxy every request arrives from the proxy's IP, which would
    turn the per-client limit into one shared limit (one team could lock out all
    others). Set SAFECARE_TRUSTED_PROXIES to the proxy IP to fix that. A client
    that is not a trusted proxy cannot spoof its IP with this header.
    """
    peer = request.client.host if request.client else None
    client = client_ip(
        peer,
        request.headers.get("x-forwarded-for"),
        getattr(settings, "trusted_proxies", frozenset()),
    )
    if not limiter.allow(client):
        logger.warning("rate limit exceeded for %s", client)
        raise _too_many()


def enforce_global_limit() -> None:
    """Service-wide cap, checked after authentication so unauthenticated floods
    cannot use up the shared budget when a token is configured."""
    if not global_limiter.allow(GLOBAL_KEY):
        logger.warning("global rate limit exceeded")
        raise _too_many()


def require_api_token(x_api_key: str | None = Header(default=None)) -> None:
    if not token_is_valid(x_api_key, settings.api_token):
        logger.warning("rejected request with missing or invalid API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(mode="demo" if settings.demo_mode else "llm")


# Plain `def` (not `async def`): the Gemini SDK call is blocking, and FastAPI runs
# sync endpoints in a thread pool so one slow model call cannot stall every request.
@app.post(
    "/api/triage",
    response_model=TriageDecision,
    dependencies=[
        Depends(enforce_rate_limit),
        Depends(require_api_token),
        Depends(enforce_global_limit),
    ],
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
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The model could not complete this request. Please try again.",
        ) from None
