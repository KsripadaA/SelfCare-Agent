import json
from collections.abc import Callable

from openai import OpenAI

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


def _openai_decision(
    message: str,
    history: list[ConversationTurn],
) -> TriageDecision:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")

    client = OpenAI(api_key=settings.openai_api_key)
    conversation = [
        {"role": turn.role, "content": turn.content}
        for turn in history[-12:]
    ]
    patient_input = json.dumps({"patient_message": message}, ensure_ascii=True)
    response = client.responses.parse(
        model=settings.openai_model,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            *conversation,
            {"role": "user", "content": patient_input},
        ],
        text_format=TriageDecision,
        store=False,
    )
    if response.output_parsed is None:
        raise RuntimeError("The model did not return a structured decision.")
    return response.output_parsed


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

    decision = (llm or _openai_decision)(message, history)
    return verify_decision(decision, red_flags)
