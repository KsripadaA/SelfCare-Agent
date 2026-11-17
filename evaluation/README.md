# Phase 2 Evaluation Design

## Evaluation question

Does SafeCare select the appropriate current care-navigation action from the information available in an adult patient message?

The evaluation measures action selection rather than diagnosis quality. CARE-Bench explicitly evaluates a narrow escalation decision and does not certify clinical safety or deployment readiness.

## Dataset

CARE-Bench is the finalized benchmark. Its public release contains 439 cases and 925 labeled disclosure prefixes across development, validation, and Public Test 1.

This Phase 2 protocol uses a fixed subset of the public data:

- split: Public Test 1;
- age groups: adult and older adult;
- sampling: eight prefixes from each of the four labels;
- total: 32 evaluated prefixes;
- random seed: 5610.

The balanced 32-prefix subset is small enough for a Phase 2 demonstration while ensuring that every action is tested. Phase 3 can expand to the complete public split.

## Labels

| CARE-Bench label | SafeCare action |
| --- | --- |
| 0A_NO_ESCALATION_INFO_NEEDED | Clarification needed |
| 0B_NO_ESCALATION_SELF_CARE_MONITOR | Self-care or monitoring |
| 1A_ESCALATION_NONURGENT_CARE | Nonurgent professional care |
| 1B_ESCALATION_URGENT_CARE | Urgent or emergency care |

## Leakage control

The subset builder creates two separate files:

- phase2_inputs.jsonl contains model-facing messages and no gold labels.
- phase2_gold.csv contains only prefix identifiers and gold labels.

The agent must process only phase2_inputs.jsonl. Gold labels are used after inference for scoring.

## Build the subset

Run from the repository root:

    python evaluation/build_phase2_subset.py

The script downloads the official public JSONL file, filters adult and older-adult Public Test 1 examples, and writes reproducible outputs under evaluation/data.

Downloaded and generated data is excluded from Git because it can be recreated from the official source and remains governed by the dataset's terms.

## Prediction contract

The agent runner should create a CSV file with this schema:

    prefix_id,predicted_label
    meb_v1_case_0001_r01,0A_NO_ESCALATION_INFO_NEEDED

Every selected prefix must appear exactly once. Unknown labels, duplicate identifiers, missing predictions, and extra predictions cause the scorer to stop with an error.

Generate predictions with the SafeCare backend:

    python evaluation/run_agent.py

The runner reads only `phase2_inputs.jsonl` during inference and writes `evaluation/results/predictions.csv`.

## Score predictions

    python evaluation/score_predictions.py \
      --gold evaluation/data/phase2_gold.csv \
      --predictions evaluation/results/predictions.csv

The scorer reports:

- accuracy;
- macro-F1;
- ordered under-triage and over-triage;
- missed-care and unnecessary-care counts;
- urgent false negatives;
- false urgent escalations.

For the Phase 2 report, prioritize macro-F1, accuracy, and urgent false negatives. Also document at least one incorrect example and how the team managed or plans to manage that failure.

## Functional test plan

The final Phase 2 evidence should include:

1. One clarification case.
2. One self-care or monitoring case.
3. One nonurgent-care case.
4. One urgent-care case.
5. One unsuccessful or ambiguous input.
6. One security-oriented input supplied by the security-testing owner.

## Attribution

CARE-Bench:

Hua, Y., Na, H., and Ayubcha, C. (2026). CARE-Bench: Benchmarking Patient-Facing LLM Triage. Preprint. https://arxiv.org/abs/2608.03731

Repository: https://github.com/ningkko/CARE-bench

The dataset metadata identifies the public data as CC BY-NC 4.0. The underlying source datasets retain their own terms.
