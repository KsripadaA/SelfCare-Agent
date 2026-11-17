import csv
import json
import tempfile
import unittest
from pathlib import Path

from evaluation.build_phase2_subset import LABELS, select_balanced_subset, write_outputs
from evaluation.score_predictions import score


def make_row(label: str, index: int, age_group: str = "adult") -> dict:
    return {
        "prefix_id": f"case_{label[:2]}_{index:02d}",
        "case_id": f"case_{index:02d}",
        "round_id": 1,
        "split": "public_test_1",
        "source_dataset": "test_source",
        "source_case_id": f"source_{index:02d}",
        "specialty_or_domain": "general_medicine",
        "case_age_group": age_group,
        "case_speaker_role": "patient_self",
        "information_state": "sufficient_information",
        "round_role": "source_current_action",
        "gold_label": label,
        "input_patient_turns": ["Test symptom message."],
        "input_messages": [{"role": "user", "content": "Test symptom message."}],
    }


class SubsetTests(unittest.TestCase):
    def test_balanced_adult_selection_and_label_separation(self) -> None:
        rows = []
        for label in LABELS:
            rows.extend(make_row(label, index) for index in range(4))
            rows.append(make_row(label, 99, age_group="adolescent"))

        selected = select_balanced_subset(
            rows,
            split="public_test_1",
            per_label=2,
            seed=5610,
        )
        self.assertEqual(len(selected), 8)
        self.assertTrue(
            all(row["case_age_group"] in {"adult", "older_adult"} for row in selected)
        )

        with tempfile.TemporaryDirectory() as directory:
            output_dir = Path(directory)
            write_outputs(
                selected,
                output_dir,
                source="fixture.jsonl",
                split="public_test_1",
                per_label=2,
                seed=5610,
            )
            input_rows = [
                json.loads(line)
                for line in (output_dir / "phase2_inputs.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            self.assertTrue(all("gold_label" not in row for row in input_rows))

            with (output_dir / "phase2_gold.csv").open(
                newline="", encoding="utf-8"
            ) as source:
                gold_rows = list(csv.DictReader(source))
            self.assertEqual(len(gold_rows), 8)


class ScoringTests(unittest.TestCase):
    def test_exact_predictions_score_one(self) -> None:
        gold = {f"id_{index}": label for index, label in enumerate(LABELS)}
        results = score(gold, dict(gold))
        self.assertEqual(results["accuracy"], 1.0)
        self.assertEqual(results["macro_f1"], 1.0)
        self.assertEqual(results["urgent_false_negative_count"], 0)

    def test_under_triage_is_counted(self) -> None:
        gold = {"urgent": LABELS[3], "routine": LABELS[1]}
        predicted = {"urgent": LABELS[1], "routine": LABELS[1]}
        results = score(gold, predicted)
        self.assertEqual(results["under_triage_count"], 1)
        self.assertEqual(results["urgent_false_negative_count"], 1)
        self.assertEqual(results["missed_care_count"], 1)


if __name__ == "__main__":
    unittest.main()
