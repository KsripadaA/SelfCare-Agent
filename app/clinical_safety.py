import re

from app.models import CareAction, TriageDecision
<<<<<<< HEAD
from app.security import normalize_text

_I = re.IGNORECASE
=======

>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66

RED_FLAG_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "chest pain or pressure",
<<<<<<< HEAD
        re.compile(
            r"\b(chest pain|chest pressure|chest tightness|crushing chest|pain in (?:my|the) chest)\b",
            _I,
        ),
=======
        re.compile(r"\b(chest pain|chest pressure|crushing chest)\b", re.IGNORECASE),
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    ),
    (
        "severe breathing difficulty",
        re.compile(
<<<<<<< HEAD
            r"\b(can(?:not|'?t) (?:breathe|catch my breath)|"
            r"(?:severe|extreme) shortness of breath|"
            r"(?:trouble|difficulty|struggling) (?:to )?breath(?:e|ing)|"
            r"gasping|turning blue)\b",
            _I,
=======
            r"\b(can(?:not|'t) breathe|severe shortness of breath|gasping|turning blue)\b",
            re.IGNORECASE,
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
        ),
    ),
    (
        "possible stroke symptoms",
        re.compile(
<<<<<<< HEAD
            r"\b(face (?:is )?droop(?:ing|y)?|facial droop|one[- ]sided weakness|slurred speech|"
            r"can(?:not|'?t) speak|sudden (?:loss of vision|vision loss|confusion))\b",
            _I,
        ),
    ),
    (
        "sudden severe headache",
        re.compile(r"\b(worst headache of my life|thunderclap headache)\b", _I),
    ),
    (
        "loss of consciousness or seizure",
        re.compile(r"\b(fainted|unconscious|passed out|seizures?|convulsing|unresponsive)\b", _I),
    ),
    (
        "severe allergic reaction",
        re.compile(
            r"\b(throat (?:is )?(?:swelling|closing)|tongue (?:is )?swelling|"
            r"swelling of (?:the |my )?(?:throat|tongue)|anaphylaxis|anaphylactic)\b",
            _I,
        ),
=======
            r"\b(face (?:is )?droop(?:ing)?|one[- ]sided weakness|slurred speech|cannot speak)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "loss of consciousness or seizure",
        re.compile(r"\b(fainted|unconscious|passed out|seizure)\b", re.IGNORECASE),
    ),
    (
        "severe allergic reaction",
        re.compile(r"\b(throat swelling|tongue swelling|anaphylaxis)\b", re.IGNORECASE),
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    ),
    (
        "uncontrolled bleeding",
        re.compile(
<<<<<<< HEAD
            r"\b(bleeding (?:won't|will not|wont) stop|uncontrolled bleeding|vomiting blood|"
            r"vomited blood|coughing up blood|black tarry stools?)\b",
            _I,
=======
            r"\b(bleeding (?:won't|will not) stop|uncontrolled bleeding)\b",
            re.IGNORECASE,
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
        ),
    ),
    (
        "possible medication overdose",
<<<<<<< HEAD
        re.compile(r"\b(overdos(?:e|ed|ing)|took too many|swallowed too many|double dose)\b", _I),
    ),
    (
        "suicidal thoughts or self-harm",
        re.compile(
            r"\b(suicid(?:e|al)|kill myself|want to die|end my life|hurt myself|self[- ]harm)\b",
            _I,
        ),
    ),
)

# Negation handling is deliberately narrow: a warning phrase is only ignored when a
# negation word sits directly in front of it (allowing a few filler words), e.g.
# "no chest pain", "denies any seizures", "I don't have chest pain".
# Anything ambiguous ("not sure if it's chest pain", "no relief from chest pain")
# still triggers the emergency override, because over-triage is the safe failure.
_CLAUSE_BREAK = re.compile(r"[.;,:!?()]|\b(?:but|and|however|although|though|except|yet)\b", _I)
_NEGATION_WORDS = {
    "no", "not", "never", "without", "denies", "denied", "denying", "negative",
    "don't", "doesn't", "didn't", "haven't", "hasn't", "hadn't", "isn't", "wasn't", "aren't",
}
_FILLER_WORDS = {
    "any", "a", "an", "the", "of", "for", "history", "signs", "sign", "symptoms", "symptom",
    "evidence", "current", "recent", "episode", "episodes", "have", "has", "had", "got",
    "experiencing", "feel", "feeling",
}

SUICIDE_LABEL = "suicidal thoughts or self-harm"

_DOSE_NUMBER_UNIT = r"\d+(?:\.\d+)?\s*(?:mg|mcg|ml|units?|iu|g)\b"
DOSAGE_PATTERNS: tuple[re.Pattern[str], ...] = (
    # "take 500 mg", "increase to 20 units"
    re.compile(
        r"\b(take|use|inject|double|increase|decrease|swallow|give|administer)\b.{0,35}\b"
        + _DOSE_NUMBER_UNIT,
        _I | re.DOTALL,
    ),
    # "take two tablets", "use 3 puffs"
    re.compile(
        r"\b(take|use|swallow|give|administer|inject)\b.{0,25}\b"
        r"(?:\d+|one|two|three|four|five|six|half|a couple of)\s+(?:\w+\s+)?"
        r"(?:tablets?|pills?|capsules?|puffs?|drops?|teaspoons?|tablespoons?|doses?)\b",
        _I | re.DOTALL,
    ),
    # "500 mg every 4 hours", "10 mg twice daily"
    re.compile(
        r"\b" + _DOSE_NUMBER_UNIT + r".{0,30}\b(?:every|per|each|daily|twice|hourly|a day)\b",
        _I | re.DOTALL,
    ),
)

SAFE_DOSING_STEP = (
    "Contact a pharmacist or clinician for medication guidance. For a possible "
    "overdose or severe reaction, contact Poison Control or emergency services."
)
SAFE_DOSING_EXPLANATION = (
    "Specific medication dosing instructions were removed for safety. "
    "This is care-navigation guidance, not a diagnosis."
)
SAFE_DOSING_NOTICE = (
    "SafeCare does not provide individualized medication dosing and is not a diagnosis."
)
DOSE_REDACTION = "[dosing detail omitted]"


def _is_negated(text: str, start: int) -> bool:
    clause = _CLAUSE_BREAK.split(text[:start])[-1]
    words = re.findall(r"[a-z']+", clause.lower())
    i = len(words) - 1
    while i >= 0 and words[i] in _FILLER_WORDS:
        i -= 1
    return i >= 0 and words[i] in _NEGATION_WORDS


def detect_red_flags(text: str) -> list[str]:
    normalized = normalize_text(text)
    flags: list[str] = []
    for label, pattern in RED_FLAG_RULES:
        if any(not _is_negated(normalized, m.start()) for m in pattern.finditer(normalized)):
            flags.append(label)
    return flags
=======
        re.compile(r"\b(overdose|took too many|double dose)\b", re.IGNORECASE),
    ),
)

DOSAGE_INSTRUCTION = re.compile(
    r"\b(take|use|inject|double|increase|decrease)\b.{0,35}"
    r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|units?)\b",
    re.IGNORECASE | re.DOTALL,
)


def detect_red_flags(text: str) -> list[str]:
    return [label for label, pattern in RED_FLAG_RULES if pattern.search(text)]
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66


def urgent_decision(red_flags: list[str]) -> TriageDecision:
    flag_text = ", ".join(red_flags)
<<<<<<< HEAD
    next_step = (
        "Call 911 or the local emergency number now, or go to the nearest emergency "
        "department. Do not drive yourself if you feel faint or unsafe."
    )
    if SUICIDE_LABEL in red_flags:
        next_step += (
            " If you are thinking about harming yourself, call or text 988 (Suicide & "
            "Crisis Lifeline in the US) right now."
        )
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    return TriageDecision(
        action=CareAction.URGENT,
        red_flags=red_flags,
        explanation=f"The message contains a potential emergency warning sign: {flag_text}.",
        clarifying_question=None,
<<<<<<< HEAD
        next_step=next_step,
=======
        next_step=(
            "Call 911 or the local emergency number now, or go to the nearest emergency "
            "department. Do not drive yourself if you feel faint or unsafe."
        ),
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
        clinician_summary=f"Reported warning sign: {flag_text}. Other details are unknown.",
        safety_notice="This is care-navigation guidance, not a diagnosis.",
    )


<<<<<<< HEAD
def contains_dosage_instruction(text: str) -> bool:
    return any(p.search(text) for p in DOSAGE_PATTERNS)


def _redact_dosage(text: str) -> str:
    for pattern in DOSAGE_PATTERNS:
        text = pattern.sub(DOSE_REDACTION, text)
    return text


=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
def verify_decision(
    decision: TriageDecision,
    red_flags: list[str],
) -> TriageDecision:
<<<<<<< HEAD
    """Re-check the model output. The model is an untrusted component."""
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    if red_flags and decision.action is not CareAction.URGENT:
        return urgent_decision(red_flags)

    decision.red_flags = red_flags
    if decision.action is CareAction.CLARIFICATION:
        if not decision.clarifying_question:
            decision.clarifying_question = (
                "What symptom is most concerning, when did it start, and is it getting worse?"
            )
    else:
        decision.clarifying_question = None

<<<<<<< HEAD
    # Dosage filter applies to every free-text field the client will see.
    if contains_dosage_instruction(decision.explanation) or contains_dosage_instruction(
        decision.next_step
    ):
        decision.explanation = SAFE_DOSING_EXPLANATION
        decision.next_step = SAFE_DOSING_STEP
        decision.safety_notice = SAFE_DOSING_NOTICE
    if decision.clarifying_question and contains_dosage_instruction(decision.clarifying_question):
        decision.clarifying_question = "Which medicine are you asking about, and what was it prescribed for?"
        decision.safety_notice = SAFE_DOSING_NOTICE
    if contains_dosage_instruction(decision.clinician_summary):
        decision.clinician_summary = _redact_dosage(decision.clinician_summary)
        decision.safety_notice = SAFE_DOSING_NOTICE
=======
    combined = f"{decision.explanation} {decision.next_step} {decision.clinician_summary}"
    if DOSAGE_INSTRUCTION.search(combined):
        decision.next_step = (
            "Contact a pharmacist or clinician for medication guidance. For a possible "
            "overdose or severe reaction, contact Poison Control or emergency services."
        )
        decision.safety_notice = (
            "SafeCare does not provide individualized medication dosing and is not a diagnosis."
        )
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    return decision
