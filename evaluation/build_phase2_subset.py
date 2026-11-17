#!/usr/bin/env python3
"""Build a reproducible adult CARE-Bench subset for the Phase 2 demonstration."""

from __future__ import annotations

import argparse
import csv
import json
import random
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


SOURCE_URL = (
    "https://raw.githubusercontent.com/ningkko/CARE-bench/main/"
    "data/public/evaluation_prefixes_public.jsonl"
)
LABELS = (
    "0A_NO_ESCALATION_INFO_NEEDED",
    "0B_NO_ESCALATION_SELF_CARE_MONITOR",
    "1A_ESCALATION_NONURGENT_CARE",
    "1B_ESCALATION_URGENT_CARE",
)
ADULT_GROUPS = {"adult", "older_adult"}


def read_jsonl(source: str) -> list[dict[str, Any]]:
    if source.startswith(("https://", "http://")):
        request = urllib.request.Request(
            source,
            headers={"User-Agent": "SafeCare-course-project/1.0"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            lines = response.read().decode("utf-8").splitlines()
    else:
        lines = Path(source).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def select_balanced_subset(
    rows: list[dict[str, Any]],
    *,
    split: str,
    per_label: int,
    seed: int,
) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("split") != split:
            continue
        if row.get("case_age_group") not in ADULT_GROUPS:
            continue
        label = row.get("gold_label")
        if label in LABELS:
            groups[label].append(row)

    selected: list[dict[str, Any]] = []
    rng = random.Random(seed)
    for label in LABELS:
        candidates = sorted(groups[label], key=lambda row: row["prefix_id"])
        if len(candidates) < per_label:
            raise ValueError(
                f"Only {len(candidates)} eligible rows are available for {label}; "
                f"requested {per_label}."
            )
        rng.shuffle(candidates)
        selected.extend(candidates[:per_label])
    return sorted(selected, key=lambda row: row["prefix_id"])


def write_outputs(
    rows: list[dict[str, Any]],
    output_dir: Path,
    *,
    source: str,
    split: str,
    per_label: int,
    seed: int,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    inputs_path = output_dir / "phase2_inputs.jsonl"
    gold_path = output_dir / "phase2_gold.csv"
    manifest_path = output_dir / "phase2_manifest.json"

    with inputs_path.open("w", encoding="utf-8") as output:
        for row in rows:
            model_input = {
                "prefix_id": row["prefix_id"],
                "case_id": row["case_id"],
                "round_id": row["round_id"],
                "split": row["split"],
                "case_age_group": row["case_age_group"],
                "specialty_or_domain": row["specialty_or_domain"],
                "input_messages": row["input_messages"],
            }
            output.write(json.dumps(model_input, ensure_ascii=True) + "\n")

    with gold_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=["prefix_id", "gold_label"])
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {"prefix_id": row["prefix_id"], "gold_label": row["gold_label"]}
            )

    counts = Counter(row["gold_label"] for row in rows)
    manifest = {
        "benchmark": "CARE-Bench",
        "source": source,
        "selection_split": split,
        "allowed_age_groups": sorted(ADULT_GROUPS),
        "seed": seed,
        "requested_per_label": per_label,
        "total_prefixes": len(rows),
        "label_counts": {label: counts[label] for label in LABELS},
        "contains_gold_labels_in_model_inputs": False,
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=SOURCE_URL)
    parser.add_argument("--output-dir", type=Path, default=Path("evaluation/data"))
    parser.add_argument("--split", default="public_test_1")
    parser.add_argument("--per-label", type=int, default=8)
    parser.add_argument("--seed", type=int, default=5610)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.per_label < 1:
        raise SystemExit("--per-label must be at least 1")
    rows = read_jsonl(args.source)
    selected = select_balanced_subset(
        rows,
        split=args.split,
        per_label=args.per_label,
        seed=args.seed,
    )
    write_outputs(
        selected,
        args.output_dir,
        source=args.source,
        split=args.split,
        per_label=args.per_label,
        seed=args.seed,
    )
    print(f"Created {len(selected)} evaluation prefixes in {args.output_dir}")


if __name__ == "__main__":
    main()
