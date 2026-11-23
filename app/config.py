import os
from dataclasses import dataclass


def _as_int(value: str | None, default: int) -> int:
    try:
        return int(value) if value is not None else default
    except ValueError:
        return default


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    demo_mode: bool = _as_bool(os.getenv("SAFECARE_DEMO_MODE"), False)
    # Optional shared secret. When set, /api/triage requires an X-API-Key header.
    api_token: str | None = os.getenv("SAFECARE_API_TOKEN")
    rate_limit_requests: int = _as_int(os.getenv("SAFECARE_RATE_LIMIT"), 20)
    rate_limit_window_seconds: int = _as_int(os.getenv("SAFECARE_RATE_WINDOW"), 60)
    # Service-wide cap across ALL clients per window. Protects the Gemini quota/bill
    # even if many machines (or a shared NAT) hit the service at once.
    global_rate_limit_requests: int = _as_int(os.getenv("SAFECARE_GLOBAL_RATE_LIMIT"), 120)
    # Comma-separated IPs of OUR reverse proxies (e.g. "127.0.0.1"). Only requests
    # arriving from these may set the client IP via X-Forwarded-For. Empty = ignore XFF.
    trusted_proxies: frozenset[str] = frozenset(
        ip.strip() for ip in os.getenv("SAFECARE_TRUSTED_PROXIES", "").split(",") if ip.strip()
    )
    # Browser origins allowed to call the API (the deployed frontend URL).
    allowed_origins: tuple[str, ...] = tuple(
        o.strip().rstrip("/")
        for o in os.getenv("SAFECARE_ALLOWED_ORIGINS", "https://localhost:5173").split(",")
        if o.strip() and o.strip() != "*"
    )
    # Interactive docs are OFF by default (secure default). Set SAFECARE_ENABLE_DOCS=true
    # locally to use /docs.
    enable_docs: bool = _as_bool(os.getenv("SAFECARE_ENABLE_DOCS"), False)


settings = Settings()
