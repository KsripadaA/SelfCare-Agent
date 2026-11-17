from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import agent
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


def test_gemini_structured_response_is_parsed(monkeypatch):
    parsed_response = {
        "action": "0B_NO_ESCALATION_SELF_CARE_MONITOR",
        "red_flags": [],
        "explanation": "The symptoms appear mild based on the supplied information.",
        "clarifying_question": None,
        "next_step": "Monitor symptoms and seek care if they worsen.",
        "clinician_summary": "User reported mild cold symptoms.",
        "safety_notice": "This is not a diagnosis.",
    }

    class FakeModels:
        def generate_content(self, **kwargs):
            assert kwargs["model"] == "gemini-3.5-flash-lite"
            assert "current_patient_message" in kwargs["contents"]
            assert kwargs["config"].response_mime_type == "application/json"
            return SimpleNamespace(parsed=parsed_response, text=None)

    class FakeClient:
        def __init__(self, api_key):
            assert api_key == "test-key"
            self.models = FakeModels()

    monkeypatch.setattr(
        agent,
        "settings",
        SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="gemini-3.5-flash-lite",
            demo_mode=False,
        ),
    )
    monkeypatch.setattr(agent.genai, "Client", FakeClient)

    decision = agent._gemini_decision("I have a mild cold.", [])
    assert decision.action is CareAction.SELF_CARE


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
