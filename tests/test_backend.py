from fastapi.testclient import TestClient

from app.agent import triage_message
from app.main import app
from app.models import CareAction, TriageDecision


def self_care_llm(message, history):
    return TriageDecision(
        action=CareAction.SELF_CARE,
        red_flags=[],
        explanation="The reported symptoms are mild.",
        clarifying_question=None,
        next_step="Monitor symptoms and use ordinary supportive care.",
        clinician_summary="User reported mild symptoms.",
        safety_notice="This is not a diagnosis.",
    )


def test_backend_returns_care_bench_label():
    decision = triage_message("I have a mild cold.", llm=self_care_llm)
    assert decision.action.value == "0B_NO_ESCALATION_SELF_CARE_MONITOR"


def test_red_flag_prevents_under_triage():
    decision = triage_message("I have crushing chest pain.", llm=self_care_llm)
    assert decision.action is CareAction.URGENT
    assert decision.red_flags == ["chest pain or pressure"]


def test_health_endpoint():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_blank_input_is_rejected():
    response = TestClient(app).post(
        "/api/triage",
        json={"message": "   ", "conversation": []},
    )
    assert response.status_code == 422
