import os
from dataclasses import dataclass


<<<<<<< HEAD
def _as_int(value: str | None, default: int) -> int:
    try:
        return int(value) if value is not None else default
    except ValueError:
        return default


=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    demo_mode: bool = _as_bool(os.getenv("SAFECARE_DEMO_MODE"), False)
<<<<<<< HEAD
    # Optional shared secret. When set, /api/triage requires an X-API-Key header.
    api_token: str | None = os.getenv("SAFECARE_API_TOKEN")
    rate_limit_requests: int = _as_int(os.getenv("SAFECARE_RATE_LIMIT"), 20)
    rate_limit_window_seconds: int = _as_int(os.getenv("SAFECARE_RATE_WINDOW"), 60)
    # Set SAFECARE_ENABLE_DOCS=false in deployment to hide /docs and /openapi.json.
    enable_docs: bool = _as_bool(os.getenv("SAFECARE_ENABLE_DOCS"), True)
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66


settings = Settings()
