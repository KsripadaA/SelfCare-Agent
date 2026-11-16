import json
from collections.abc import Callable

from google import genai
from google.genai import types

from app.clinical_safety import detect_red_flags, urgent_decision, verify_decision
from app.config import settings
from app.models import CareAction, ConversationTurn, TriageDecision
from app.prompts import SYSTEM_PROMPT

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
    clinical_text = " ".join([turn.content for turn in history] + [message])
    red_flags = detect_red_flags(clinical_text)
    if red_flags:
        return urgent_decision(red_flags)

    if settings.demo_mode and llm is None:
        return _demo_decision(message)

    decision = (llm or _gemini_decision)(message, history)
    return verify_decision(decision, red_flags)
