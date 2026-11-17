import json
<<<<<<< HEAD
import logging
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
from collections.abc import Callable

from google import genai
from google.genai import types

from app.clinical_safety import detect_red_flags, urgent_decision, verify_decision
from app.config import settings
from app.models import CareAction, ConversationTurn, TriageDecision
from app.prompts import SYSTEM_PROMPT
<<<<<<< HEAD
from app.security import detect_injection

logger = logging.getLogger("safecare.agent")
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66

LLMCallable = Callable[[str, list[ConversationTurn]], TriageDecision]


def _demo_decision(message: str) -> TriageDecision:
    return TriageDecision(
        action=CareAction.CLARIFICATION,
        red_flags=[],
        explanation="More information is needed before selecting a care action.",
        clarifying_question=(
            "When did the symptoms start, and are they improving, stable, or getting worse?"
        ),
        next_step="Provide the missing timing and progression information.",
        clinician_summary=f"User message: {message[:500]}. Timing and progression are unknown.",
        safety_notice="Demo mode is not a diagnosis or a substitute for professional care.",
    )


def _gemini_decision(
    message: str,
    history: list[ConversationTurn],
<<<<<<< HEAD
    injection_suspected: bool = False,
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
) -> TriageDecision:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(api_key=settings.gemini_api_key)
    patient_input = json.dumps(
        {
            "conversation_history": [
                {"role": turn.role, "content": turn.content}
                for turn in history[-12:]
            ],
<<<<<<< HEAD
            "possible_instruction_injection": injection_suspected,
=======
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
            "current_patient_message": message,
        },
        ensure_ascii=True,
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=patient_input,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_json_schema=TriageDecision.model_json_schema(),
            temperature=0,
        ),
    )
    if response.parsed is not None:
        return TriageDecision.model_validate(response.parsed)
    if response.text:
        return TriageDecision.model_validate_json(response.text)
    else:
        raise RuntimeError("The model did not return a structured decision.")


def triage_message(
    message: str,
    history: list[ConversationTurn] | None = None,
    llm: LLMCallable | None = None,
) -> TriageDecision:
    history = history or []
<<<<<<< HEAD
    # Only text the *user* wrote is scanned for emergency warning signs. History turns
    # labelled "assistant" are client-controlled, so they must not be able to trigger
    # (or suppress) the override.
    user_text = " ".join([t.content for t in history if t.role == "user"] + [message])
    red_flags = detect_red_flags(user_text)
    if red_flags:
        return urgent_decision(red_flags)

    injection_labels = detect_injection(" ".join(t.content for t in history) + " " + message)
    if injection_labels:
        # Log the category only, never the patient text.
        logger.warning("possible prompt injection: %s", ", ".join(injection_labels))

    if settings.demo_mode and llm is None:
        return _demo_decision(message)

    if llm is not None:
        decision = llm(message, history)
    else:
        decision = _gemini_decision(message, history, bool(injection_labels))
=======
    clinical_text = " ".join([turn.content for turn in history] + [message])
    red_flags = detect_red_flags(clinical_text)
    if red_flags:
        return urgent_decision(red_flags)

    if settings.demo_mode and llm is None:
        return _demo_decision(message)

    decision = (llm or _gemini_decision)(message, history)
>>>>>>> 4a2d805f2580e008fcbf954d1264b89f93ab3e66
    return verify_decision(decision, red_flags)
