import csv
import json

from app.models import CareAction, TriageDecision
from evaluation import run_agent


def test_runner_writes_prediction_contract(tmp_path, monkeypatch):
    inputs = tmp_path / "inputs.jsonl"
    output = tmp_path / "predictions.csv"
    inputs.write_text(
        json.dumps(
            {
                "prefix_id": "case_1",
                "input_messages": [{"role": "user", "content": "Mild cold."}],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        run_agent,
        "triage_message",
        lambda message, history: TriageDecision(
            action=CareAction.SELF_CARE,
            red_flags=[],
            explanation="Mild symptoms.",
            clarifying_question=None,
            next_step="Monitor.",
            clinician_summary="Mild cold reported.",
            safety_notice="Not a diagnosis.",
        ),
    )

    assert run_agent.run(inputs, output) == 1
    with output.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert rows == [
        {
            "prefix_id": "case_1",
            "predicted_label": "0B_NO_ESCALATION_SELF_CARE_MONITOR",
        }
    ]
