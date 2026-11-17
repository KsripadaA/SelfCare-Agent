#!/usr/bin/env python3
"""Run SafeCare on label-free Phase 2 inputs and write prediction codes."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from app.agent import triage_message
from app.models import ConversationTurn


def load_inputs(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def split_conversation(
    messages: list[dict[str, str]],
) -> tuple[str, list[ConversationTurn]]:
    if not messages:
        raise ValueError("Evaluation example has no input_messages.")
    if messages[-1].get("role") != "user":
        raise ValueError("The final CARE-Bench input message must have role 'user'.")

    current_message = messages[-1].get("content", "").strip()
    history = [ConversationTurn.model_validate(message) for message in messages[:-1]]
    return current_message, history


def run(inputs_path: Path, output_path: Path) -> int:
    rows = load_inputs(inputs_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(
            output,
            fieldnames=["prefix_id", "predicted_label"],
        )
        writer.writeheader()
        for row in rows:
            message, history = split_conversation(row["input_messages"])
            decision = triage_message(message, history)
            writer.writerow(
                {
                    "prefix_id": row["prefix_id"],
                    "predicted_label": decision.action.value,
                }
            )
    return len(rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inputs",
        type=Path,
        default=Path("evaluation/data/phase2_inputs.jsonl"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("evaluation/results/predictions.csv"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    count = run(args.inputs, args.output)
    print(f"Wrote {count} predictions to {args.output}")


if __name__ == "__main__":
    main()
