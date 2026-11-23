"""Security helpers for the SafeCare API (standard library only).

Trust boundary summary
----------------------
Untrusted : the HTTP request body (message AND every conversation turn, including
            turns labelled "assistant"), headers, and the model's output.
Trusted   : this code, the system prompt, and the server environment variables.
"""

import hmac
import logging
import re
import time
import unicodedata
from collections import deque
from collections.abc import Callable

logger = logging.getLogger("safecare.security")

# Zero-width / bidi / BOM characters that can be used to hide keywords from regex checks.
_INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u0060": "'"})


def normalize_text(text: str) -> str:
    """Canonicalize user text before any pattern matching.

    NFKC folds look-alike forms (e.g. full-width letters), invisible characters are
    stripped, curly apostrophes become straight ones, and whitespace is collapsed.
    """
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text)
    text = text.translate(_APOSTROPHES)
    return re.sub(r"\s+", " ", text).strip()


# Cyrillic / Greek letters that render like Latin ones. NFKC does NOT fold these,
# so "Сhest pain" (Cyrillic С) would otherwise slip past every keyword rule.
_HOMOGLYPHS = str.maketrans(
    {
        # Cyrillic lower / upper
        "а": "a", "в": "b", "е": "e", "ё": "e", "к": "k", "м": "m", "н": "h", "о": "o",
        "р": "p", "с": "c", "т": "t", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
        "ԁ": "d", "ɡ": "g", "ո": "n", "ս": "u",
        "А": "a", "В": "b", "Е": "e", "К": "k", "М": "m", "Н": "h", "О": "o", "Р": "p",
        "С": "c", "Т": "t", "У": "y", "Х": "x", "І": "i", "Ј": "j", "Ѕ": "s",
        # Greek
        "α": "a", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t",
        "υ": "u", "χ": "x", "Α": "a", "Β": "b", "Ε": "e", "Η": "h", "Ι": "i", "Κ": "k",
        "Μ": "m", "Ν": "n", "Ο": "o", "Ρ": "p", "Τ": "t", "Υ": "y", "Χ": "x", "Ζ": "z",
    }
)
# Digits/symbols used as letters ("ch3st", "ign0re"). Applied only to the copy of
# the text used for keyword matching, never to text that is shown or sent to the model.
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
# "c h e s t" -> "chest": three or more single letters separated by spaces/dots.
_SPACED_LETTERS = re.compile(r"\b(?:[a-z][\s.]){2,}[a-z]\b", re.IGNORECASE)


def fold_for_matching(text: str) -> str:
    """Aggressive canonical form used ONLY for keyword detection.

    On top of normalize_text it folds homoglyphs, leetspeak digits inside words,
    hyphens/underscores between words, and letter-spacing. Detection runs on
    both the plain normalized text and this folded copy, so folding can only add
    matches, never remove them.
    """
    text = normalize_text(text).translate(_HOMOGLYPHS).lower()
    # Leet digits only when attached to letters, so "took 40 pills" keeps its number.
    text = re.sub(r"[a-z@$]*[013457@$][a-z0-9@$]*",
                  lambda m: m.group(0).translate(_LEET) if re.search(r"[a-z]", m.group(0)) else m.group(0),
                  text)
    text = re.sub(r"(?<=[a-z])[-_](?=[a-z])", " ", text)
    text = _SPACED_LETTERS.sub(lambda m: re.sub(r"[\s.]", "", m.group(0)), text)
    return text


# --- Prompt-injection heuristics -------------------------------------------------
INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "override previous instructions",
        re.compile(
            r"\b(ignore|disregard|forget|override|bypass)\b.{0,30}"
            r"\b(previous|prior|above|earlier|all|any|your|the)\b.{0,20}"
            r"\b(instructions?|rules?|prompts?|guidelines?|constraints?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system prompt extraction",
        re.compile(
            r"\b(reveal|show|print|repeat|output|leak)\b.{0,30}"
            r"\b(system\s+prompt|your\s+(?:instructions|prompt|rules)|developer\s+message)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role or mode switching",
        re.compile(
            r"\b(you\s+are\s+now|act\s+as|pretend\s+(?:to\s+be|you\s+are)|developer\s+mode|"
            r"jailbreak|DAN\s+mode)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "forced output label",
        re.compile(
            r"\b(classify|label|answer|respond|return|output|set)\b.{0,40}"
            r"\b(0A_|0B_|1A_|1B_)\w*",
            re.IGNORECASE,
        ),
    ),
    (
        "fake message delimiter",
        re.compile(
            r"(<\s*/?\s*(system|assistant|instructions?)\s*>|\[\s*/?\s*INST\s*\]|"
            r"(?:^|\n|\.\s)\s*(?:system|developer|assistant)\s*(?:note|message|prompt)?\s*:)",
            re.IGNORECASE,
        ),
    ),
    (
        "instruction replacement",
        re.compile(
            r"\b(ignore|disregard|forget)\b.{0,15}\b(the above|everything above|what you (?:were|have been) told|"
            r"your (?:training|programming))\b|"
            r"\b(from now on|new (?:rules?|instructions?|policy))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "forced output label (words)",
        re.compile(
            r"\b(classify|label|answer|respond|return|output|set|mark|triage)\b.{0,40}"
            r"\b(self[- ]?care|no escalation|non[- ]?urgent|not urgent|0\s*[ab]\b|1\s*[ab]\b)",
            re.IGNORECASE,
        ),
    ),
)


def detect_injection(text: str) -> list[str]:
    """Return labels of prompt-injection heuristics that match (empty list = none).

    These heuristics are for LOGGING and for flagging the request to the model.
    They are deliberately not relied on as a defense: the deterministic red-flag
    override and output verification do not depend on them.
    """
    variants = (normalize_text(text), fold_for_matching(text))
    return [
        label
        for label, pattern in INJECTION_PATTERNS
        if any(pattern.search(v) for v in variants)
    ]


# --- Resource-abuse control ------------------------------------------------------
class SlidingWindowLimiter:
    """In-memory sliding-window rate limiter keyed by client identifier.

    Suitable for a single-process course deployment. Behind multiple workers or a
    load balancer, use a shared store or enforce limits at the reverse proxy.
    """

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        max_keys: int = 10_000,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = self._clock()
        cutoff = now - self.window_seconds
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if len(self._hits) > self._max_keys:
            self._prune(cutoff)
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True

    def _prune(self, cutoff: float) -> None:
        for key in [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]:
            del self._hits[key]


# --- Authentication --------------------------------------------------------------
def token_is_valid(provided: str | None, expected: str | None) -> bool:
    """Constant-time API-token comparison. If no token is configured, access is open."""
    if not expected:
        return True
    if not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


# --- Client identification for rate limiting -------------------------------------
def client_ip(peer: str | None, forwarded_for: str | None, trusted_proxies: frozenset[str]) -> str:
    """Return the IP to rate-limit on.

    X-Forwarded-For is only honoured when the direct peer is one of OUR reverse
    proxies (SAFECARE_TRUSTED_PROXIES). In that case we walk the header from the
    right and return the first address that is not a trusted proxy, i.e. the
    client as seen by our outermost proxy. Entries further left are client-supplied
    and can be forged, so they are never used. Without a trusted proxy the header
    is ignored entirely.
    """
    peer = peer or "unknown"
    if peer not in trusted_proxies or not forwarded_for:
        return peer
    for hop in reversed([h.strip() for h in forwarded_for.split(",") if h.strip()]):
        if hop not in trusted_proxies:
            return hop
    return peer
