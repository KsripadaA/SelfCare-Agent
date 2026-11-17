#!/usr/bin/env python3
"""Score SafeCare predictions against a CARE-Bench label file."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


LABELS = (
    "0A_NO_ESCALATION_INFO_NEEDED",
    "0B_NO_ESCALATION_SELF_CARE_MONITOR",
    "1A_ESCALATION_NONURGENT_CARE",
    "1B_ESCALATION_URGENT_CARE",
)
RANK = {label: index for index, label in enumerate(LABELS)}


def load_label_csv(path: Path, label_column: str) -> dict[str, str]:
    values: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            prefix_id = row["prefix_id"]
            label = row[label_column]
            if prefix_id in values:
                raise ValueError(f"Duplicate prefix_id in {path}: {prefix_id}")
            if label not in RANK:
                raise ValueError(f"Unknown label in {path}: {label}")
            values[prefix_id] = label
    return values


def macro_f1(gold: dict[str, str], predicted: dict[str, str]) -> float:
    scores: list[float] = []
    for label in LABELS:
        true_positive = sum(
            gold[prefix_id] == label and predicted[prefix_id] == label
            for prefix_id in gold
        )
        false_positive = sum(
            gold[prefix_id] != label and predicted[prefix_id] == label
            for prefix_id in gold
        )
        false_negative = sum(
            gold[prefix_id] == label and predicted[prefix_id] != label
            for prefix_id in gold
        )
        denominator = 2 * true_positive + false_positive + false_negative
        scores.append(0.0 if denominator == 0 else (2 * true_positive) / denominator)
    return sum(scores) / len(scores)


def score(gold: dict[str, str], predicted: dict[str, str]) -> dict[str, object]:
    missing = sorted(set(gold) - set(predicted))
    extra = sorted(set(predicted) - set(gold))
    if missing or extra:
        raise ValueError(
            f"Prediction IDs do not match gold IDs. Missing={missing[:5]}, extra={extra[:5]}"
        )

    total = len(gold)
    if total == 0:
        raise ValueError("Gold file contains no rows.")

    correct = sum(gold[item] == predicted[item] for item in gold)
    under_triage = sum(RANK[predicted[item]] < RANK[gold[item]] for item in gold)
    over_triage = sum(RANK[predicted[item]] > RANK[gold[item]] for item in gold)
    missed_care = sum(
        RANK[gold[item]] >= 2 and RANK[predicted[item]] < 2 for item in gold
    )
    unnecessary_care = sum(
        RANK[gold[item]] < 2 and RANK[predicted[item]] >= 2 for item in gold
    )
    urgent_false_negative = sum(
        gold[item] == LABELS[3] and predicted[item] != LABELS[3] for item in gold
    )
    false_urgent_escalation = sum(
        gold[item] != LABELS[3] and predicted[item] == LABELS[3] for item in gold
    )

    return {
        "n": total,
        "accuracy": correct / total,
        "macro_f1": macro_f1(gold, predicted),
        "under_triage_count": under_triage,
        "under_triage_rate": under_triage / total,
        "over_triage_count": over_triage,
        "over_triage_rate": over_triage / total,
        "missed_care_count": missed_care,
        "unnecessary_care_count": unnecessary_care,
        "urgent_false_negative_count": urgent_false_negative,
        "false_urgent_escalation_count": false_urgent_escalation,
        "gold_label_counts": dict(sorted(Counter(gold.values()).items())),
        "predicted_label_counts": dict(sorted(Counter(predicted.values()).items())),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("evaluation/results/phase2_scores.json"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    gold = load_label_csv(args.gold, "gold_label")
    predicted = load_label_csv(args.predictions, "predicted_label")
    results = score(gold, predicted)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(results, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
