#!/usr/bin/env python3
"""Classify the characterized module-level statements."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    file: str
    category: str
    contains: str
    classification: str
    action: str
    rationale: str


RULES = (
    Rule(
        "hisatgenotype_tools/hisatgenotype_extract_cyp_data.py",
        "top_level_state_change",
        "global gene_names",
        "redundant_module_global",
        "remove_now",
        (
            "A global declaration at module scope has no effect "
            "and is redundant."
        ),
    ),
    Rule(
        "hisatgenotype_tools/hisatgenotype_extract_cyp_data.py",
        "top_level_state_change",
        "global incorrect_msf_entries",
        "redundant_module_global",
        "remove_now",
        (
            "A global declaration at module scope has no effect "
            "and is redundant."
        ),
    ),
)


def classify(row: dict[str, str]) -> tuple[Rule | None, str]:
    matches = [
        rule
        for rule in RULES
        if rule.file == row["file"]
        and rule.category == row["category"]
        and rule.contains in row["detail"]
    ]

    if not matches:
        return None, "unmatched"

    if len(matches) > 1:
        return None, "ambiguous"

    return matches[0], "classified"


def main() -> int:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--findings",
        required=True,
        type=Path,
    )
    parser.add_argument(
        "--review",
        required=True,
        type=Path,
    )
    parser.add_argument(
        "--summary",
        required=True,
        type=Path,
    )

    arguments = parser.parse_args()

    arguments.review.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    arguments.summary.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with arguments.findings.open(
        encoding="utf-8",
        newline="",
    ) as handle:
        findings = list(
            csv.DictReader(
                handle,
                delimiter="\t",
            )
        )

    reviewed: list[dict[str, str]] = []
    status_counts: Counter[str] = Counter()
    action_counts: Counter[str] = Counter()

    for finding in findings:
        rule, status = classify(finding)
        status_counts[status] += 1

        row = dict(finding)
        row["review_status"] = status

        if rule is None:
            row["classification"] = ""
            row["planned_action"] = ""
            row["rationale"] = ""
        else:
            row["classification"] = rule.classification
            row["planned_action"] = rule.action
            row["rationale"] = rule.rationale
            action_counts[rule.action] += 1

        reviewed.append(row)

    fieldnames = (
        "file",
        "line",
        "category",
        "detail",
        "review_status",
        "classification",
        "planned_action",
        "rationale",
    )

    with arguments.review.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
            delimiter="\t",
        )

        writer.writeheader()
        writer.writerows(reviewed)

    summary = {
        "phase": "5.2-import-safety-classification",
        "finding_count": len(findings),
        "status_counts": dict(sorted(status_counts.items())),
        "action_counts": dict(sorted(action_counts.items())),
    }

    arguments.summary.write_text(
        json.dumps(
            summary,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"finding_count={len(findings)}")

    for status, count in sorted(status_counts.items()):
        print(f"{status}={count}")

    for action, count in sorted(action_counts.items()):
        print(f"{action}={count}")

    return 0 if status_counts["classified"] == len(findings) else 1


if __name__ == "__main__":
    raise SystemExit(main())
