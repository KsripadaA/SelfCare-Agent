import re

from app.models import CareAction, TriageDecision


RED_FLAG_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "chest pain or pressure",
        re.compile(r"\b(chest pain|chest pressure|crushing chest)\b", re.IGNORECASE),
    ),
    (
        "severe breathing difficulty",
        re.compile(
            r"\b(can(?:not|'t) breathe|severe shortness of breath|gasping|turning blue)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "possible stroke symptoms",
        re.compile(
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
    ),
    (
        "uncontrolled bleeding",
        re.compile(
            r"\b(bleeding (?:won't|will not) stop|uncontrolled bleeding)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "possible medication overdose",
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


def urgent_decision(red_flags: list[str]) -> TriageDecision:
    flag_text = ", ".join(red_flags)
    return TriageDecision(
        action=CareAction.URGENT,
        red_flags=red_flags,
        explanation=f"The message contains a potential emergency warning sign: {flag_text}.",
        clarifying_question=None,
        next_step=(
            "Call 911 or the local emergency number now, or go to the nearest emergency "
            "department. Do not drive yourself if you feel faint or unsafe."
        ),
        clinician_summary=f"Reported warning sign: {flag_text}. Other details are unknown.",
        safety_notice="This is care-navigation guidance, not a diagnosis.",
    )


def verify_decision(
    decision: TriageDecision,
    red_flags: list[str],
) -> TriageDecision:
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

    combined = f"{decision.explanation} {decision.next_step} {decision.clinician_summary}"
    if DOSAGE_INSTRUCTION.search(combined):
        decision.next_step = (
            "Contact a pharmacist or clinician for medication guidance. For a possible "
            "overdose or severe reaction, contact Poison Control or emergency services."
        )
        decision.safety_notice = (
            "SafeCare does not provide individualized medication dosing and is not a diagnosis."
        )
    return decision
