#!/usr/bin/env python3
"""Classify the external-command inventory for phased migration."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shlex
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


FILESYSTEM_COMMANDS = {
    "chmod",
    "chown",
    "cp",
    "install",
    "ln",
    "mkdir",
    "mv",
    "readlink",
    "realpath",
    "rm",
    "rmdir",
    "touch",
}

TEXT_COMMANDS = {
    "awk",
    "cat",
    "column",
    "comm",
    "cut",
    "diff",
    "echo",
    "find",
    "grep",
    "head",
    "join",
    "paste",
    "printf",
    "sed",
    "sort",
    "tail",
    "tee",
    "tr",
    "uniq",
    "wc",
    "xargs",
}

NETWORK_COMMANDS = {
    "curl",
    "ftp",
    "git",
    "lftp",
    "rsync",
    "scp",
    "sftp",
    "wget",
}

ARCHIVE_COMMANDS = {
    "bzip2",
    "bunzip2",
    "gzip",
    "gunzip",
    "tar",
    "unzip",
    "xz",
    "zip",
}

ALIGNMENT_COMMANDS = {
    "bowtie2",
    "bowtie2-build",
    "hisat2",
    "hisat2-build",
    "minimap2",
}

ALIGNMENT_PROCESSING_COMMANDS = {
    "bamtools",
    "bcftools",
    "picard",
    "samtools",
}

SEQUENCE_COMMANDS = {
    "blastn",
    "blastp",
    "makeblastdb",
    "muscle",
    "mafft",
}

BUILD_COMMANDS = {
    "cmake",
    "gcc",
    "g++",
    "make",
    "ninja",
}

INTERPRETER_COMMANDS = {
    "bash",
    "perl",
    "python",
    "python2",
    "python3",
    "R",
    "Rscript",
    "sh",
}

WRAPPER_COMMANDS = {
    "command",
    "env",
    "nice",
    "nohup",
    "sudo",
    "time",
}

SHELL_OPERATOR_PATTERN = re.compile(
    r"(\|\||&&|[|><;`]|\$\()"
)

DANGEROUS_SHELL_PATTERN = re.compile(
    r"(^|\s)(eval|exec)(\s|$)"
    r"|(^|\s)(ba)?sh\s+-c(\s|$)"
    r"|curl\b.*\|\s*(ba)?sh\b"
    r"|wget\b.*\|\s*(ba)?sh\b"
)

VARIABLE_HINTS = (
    (
        re.compile(
            r"\b("
            r"hisat2|aligner|alignment|alignview|"
            r"test_hla|index_cmd"
            r")\b",
            re.IGNORECASE,
        ),
        "alignment_and_indexing",
    ),
    (
        re.compile(
            r"\b("
            r"samtools|sambam|bamsort|bamindex|"
            r"sort_read|view_cmd|bam_cmd"
            r")\b",
            re.IGNORECASE,
        ),
        "alignment_processing",
    ),
    (
        re.compile(
            r"\b("
            r"wget|curl|ftp|download|git_clone|"
            r"clone_cmd"
            r")\b",
            re.IGNORECASE,
        ),
        "network_or_source_acquisition",
    ),
    (
        re.compile(
            r"\b("
            r"rm_cmd|mv_cmd|cp_cmd|mkdir_cmd|"
            r"link_cmd"
            r")\b",
            re.IGNORECASE,
        ),
        "filesystem_operation",
    ),
)


def read_tsv(path: Path) -> list[dict[str, str]]:
    """Read one tab-separated inventory."""

    with path.open(
        encoding="utf-8",
        newline="",
    ) as handle:
        return list(
            csv.DictReader(
                handle,
                delimiter="\t",
            )
        )


def write_tsv(
    path: Path,
    rows: Iterable[dict[str, str]],
    fieldnames: tuple[str, ...],
) -> None:
    """Write deterministic LF-only TSV output."""

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
            delimiter="\t",
            extrasaction="ignore",
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(rows)


def count_by(
    rows: Iterable[dict[str, str]],
    field: str,
) -> dict[str, int]:
    """Count rows by one field."""

    counts = Counter(
        row.get(field, "")
        for row in rows
    )

    return dict(sorted(counts.items()))


def source_scope(filename: str) -> str:
    """Classify the source location."""

    if filename.startswith("hisatgenotype_modules/"):
        return "core_runtime"

    if filename.startswith("hisatgenotype_tools/"):
        return "runtime_tool"

    if filename.startswith("etc/"):
        return "auxiliary_or_example"

    if filename.startswith("scripts/"):
        return "support_script"

    if filename.startswith("tests/"):
        return "test_code"

    if filename.startswith("tools/"):
        return "development_tool"

    return "repository_support"


def has_shell_operators(command: str) -> bool:
    """Return whether a command contains shell syntax."""

    return bool(
        SHELL_OPERATOR_PATTERN.search(command)
    )


def tokenize_literal(command: str) -> list[str]:
    """Tokenize a literal command conservatively."""

    if not command:
        return []

    try:
        return shlex.split(command)
    except ValueError:
        return []


def unwrap_executable(tokens: list[str]) -> str:
    """Remove simple command wrappers and environment assignments."""

    remaining = list(tokens)

    while remaining:
        first = Path(remaining[0]).name

        if (
            "=" in remaining[0]
            and not remaining[0].startswith(("/", "./", "../"))
            and remaining[0].split("=", 1)[0].isidentifier()
        ):
            remaining.pop(0)
            continue

        if first in WRAPPER_COMMANDS:
            remaining.pop(0)
            continue

        return first

    return ""


def known_family(executable: str) -> str:
    """Map a known executable to a functional family."""

    if executable in FILESYSTEM_COMMANDS:
        return "filesystem_operation"

    if executable in TEXT_COMMANDS:
        return "text_processing"

    if executable in NETWORK_COMMANDS:
        return "network_or_source_acquisition"

    if executable in ARCHIVE_COMMANDS:
        return "archive_or_compression"

    if executable in ALIGNMENT_COMMANDS:
        return "alignment_and_indexing"

    if executable in ALIGNMENT_PROCESSING_COMMANDS:
        return "alignment_processing"

    if executable in SEQUENCE_COMMANDS:
        return "sequence_processing"

    if executable in BUILD_COMMANDS:
        return "software_build"

    if executable in INTERPRETER_COMMANDS:
        return "interpreter_or_script"

    if executable.startswith("hisatgenotype"):
        return "hisatgenotype_runtime"

    return ""


def detect_family(
    command: str,
    preview: str,
) -> tuple[str, str, str]:
    """Detect executable, family and classification confidence."""

    tokens = tokenize_literal(command)
    executable = unwrap_executable(tokens)

    family = known_family(executable)

    if family:
        return executable, family, "high"

    combined = f"{command} {preview}"

    hint_text = re.sub(
        r"[_-]+",
        " ",
        combined,
    )

    known_executables = sorted(
        FILESYSTEM_COMMANDS
        | TEXT_COMMANDS
        | NETWORK_COMMANDS
        | ARCHIVE_COMMANDS
        | ALIGNMENT_COMMANDS
        | ALIGNMENT_PROCESSING_COMMANDS
        | SEQUENCE_COMMANDS
        | BUILD_COMMANDS
        | INTERPRETER_COMMANDS,
        key=len,
        reverse=True,
    )

    for candidate in known_executables:
        pattern = re.compile(
            rf"(?<![A-Za-z0-9_.-])"
            rf"{re.escape(candidate)}"
            rf"(?![A-Za-z0-9_.-])"
        )

        if pattern.search(combined):
            return (
                candidate,
                known_family(candidate),
                "medium",
            )

    if re.search(
        r"\bhisatgenotype(?:[-_.][A-Za-z0-9_-]+)?\b",
        combined,
        re.IGNORECASE,
    ):
        return (
            "hisatgenotype",
            "hisatgenotype_runtime",
            "medium",
        )

    for pattern, hinted_family in VARIABLE_HINTS:
        if pattern.search(hint_text):
            return "", hinted_family, "medium"

    if has_shell_operators(combined):
        return "", "shell_pipeline_or_redirection", "low"

    return "", "unknown", "low"


def impact_scope(
    family: str,
    scope: str,
) -> str:
    """Describe the possible effect of changing the call."""

    if family in {
        "alignment_and_indexing",
        "alignment_processing",
        "sequence_processing",
        "hisatgenotype_runtime",
    }:
        return "scientific_result_possible"

    if family == "network_or_source_acquisition":
        return "database_content_or_provenance"

    if family == "archive_or_compression":
        return "input_or_database_materialization"

    if family == "filesystem_operation":
        if scope in {"core_runtime", "runtime_tool"}:
            return "runtime_data_flow"

        return "operational_filesystem_state"

    if family in {
        "text_processing",
        "shell_pipeline_or_redirection",
    }:
        if scope in {"core_runtime", "runtime_tool"}:
            return "runtime_data_transformation"

        return "support_data_transformation"

    if family == "software_build":
        return "build_or_installation"

    if family == "interpreter_or_script":
        return "delegated_runtime_behavior"

    return "unknown"


def migration_strategy(
    family: str,
    shell: str,
    operators: bool,
    record_type: str,
) -> str:
    """Suggest a conservative migration mechanism."""

    if family == "filesystem_operation" and not operators:
        return "pathlib_or_shutil"

    if family == "network_or_source_acquisition":
        return "download_service_or_checked_git"

    if family == "archive_or_compression":
        return "stdlib_archive_or_checked_argv"

    if family in {
        "alignment_and_indexing",
        "alignment_processing",
        "sequence_processing",
        "hisatgenotype_runtime",
    }:
        if shell == "yes" or operators:
            return "explicit_scientific_pipeline"

        return "checked_scientific_argv_runner"

    if family == "text_processing":
        if operators:
            return "python_processing_or_explicit_pipeline"

        return "python_processing_or_checked_argv"

    if family == "software_build":
        return "checked_build_argv_runner"

    if family == "interpreter_or_script":
        return "explicit_interpreter_argv_review"

    if family == "shell_pipeline_or_redirection":
        return "explicit_subprocess_pipeline"

    if record_type == "shell":
        return "shell_script_manual_review"

    return "inspect_builder_then_checked_runner"


def calculate_priority(
    *,
    record_type: str,
    risk: str,
    family: str,
    scope: str,
    impact: str,
    shell: str,
    check: str,
    command_kind: str,
    command: str,
    operators: bool,
) -> str:
    """Assign a P0-P3 migration priority."""

    dangerous_shell = bool(
        DANGEROUS_SHELL_PATTERN.search(command)
    )

    scientific = (
        impact == "scientific_result_possible"
    )

    dynamic = command_kind not in {
        "",
        "literal_string",
        "literal_argv",
    }

    runtime = scope in {
        "core_runtime",
        "runtime_tool",
    }

    if dangerous_shell:
        return "P0"

    if record_type == "python":
        if scientific and (
            shell in {"yes", "dynamic"}
            or check != "yes"
            or dynamic
        ):
            return "P0"

        if (
            runtime
            and risk == "high"
            and shell in {"yes", "dynamic"}
        ):
            return "P0"

        if (
            family == "network_or_source_acquisition"
            and shell in {"yes", "dynamic"}
        ):
            return "P0"

    if scientific:
        return "P1"

    if family == "network_or_source_acquisition":
        return "P1"

    if risk == "high":
        return "P1"

    if family == "unknown":
        return "P1"

    if check == "manual" and runtime:
        return "P1"

    if risk == "medium" or operators:
        return "P2"

    return "P3"


def review_reasons(
    *,
    priority: str,
    family: str,
    impact: str,
    shell: str,
    check: str,
    command_kind: str,
    confidence: str,
) -> list[str]:
    """Explain why a record needs review."""

    reasons: list[str] = []

    if priority in {"P0", "P1"}:
        reasons.append(f"priority_{priority.lower()}")

    if family == "unknown":
        reasons.append("unknown_command_family")

    if impact == "scientific_result_possible":
        reasons.append("possible_scientific_effect")

    if impact == "database_content_or_provenance":
        reasons.append("database_provenance_effect")

    if shell in {"yes", "dynamic"}:
        reasons.append("shell_execution")

    if check in {"no", "manual", "dynamic"}:
        reasons.append(
            f"return_code_{check}"
        )

    if command_kind not in {
        "",
        "literal_string",
        "literal_argv",
    }:
        reasons.append("dynamic_command")

    if confidence == "low":
        reasons.append("low_classification_confidence")

    return reasons


def scientific_gate(impact: str) -> str:
    """Determine the minimum validation after migration."""

    if impact == "scientific_result_possible":
        return "unit+hla_reference+thread_matrix"

    if impact in {
        "database_content_or_provenance",
        "input_or_database_materialization",
    }:
        return "unit+database_fixture+hla_reference"

    if impact in {
        "runtime_data_flow",
        "runtime_data_transformation",
        "delegated_runtime_behavior",
    }:
        return "unit+hla_reference"

    return "unit"


def classify_python(
    rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Classify Python subprocess records."""

    output: list[dict[str, str]] = []

    for index, row in enumerate(rows, start=1):
        command = (
            row.get("literal_command", "")
            or row.get("command_preview", "")
        )

        preview = row.get("command_preview", "")
        scope = source_scope(row.get("file", ""))

        executable, family, confidence = detect_family(
            row.get("literal_command", ""),
            preview,
        )

        shell = row.get("shell", "")
        check = row.get("check", "")
        command_kind = row.get("command_kind", "")
        risk = row.get("risk", "")

        operators = has_shell_operators(command)

        impact = impact_scope(
            family,
            scope,
        )

        priority = calculate_priority(
            record_type="python",
            risk=risk,
            family=family,
            scope=scope,
            impact=impact,
            shell=shell,
            check=check,
            command_kind=command_kind,
            command=command,
            operators=operators,
        )

        reasons = review_reasons(
            priority=priority,
            family=family,
            impact=impact,
            shell=shell,
            check=check,
            command_kind=command_kind,
            confidence=confidence,
        )

        classified = dict(row)

        classified.update(
            {
                "record_id": f"python-{index:04d}",
                "record_type": "python",
                "source_scope": scope,
                "detected_executable": executable,
                "functional_family": family,
                "classification_confidence": confidence,
                "impact_scope": impact,
                "priority": priority,
                "migration_strategy": migration_strategy(
                    family,
                    shell,
                    operators,
                    "python",
                ),
                "scientific_gate": scientific_gate(
                    impact
                ),
                "review_required": (
                    "yes"
                    if priority in {"P0", "P1"}
                    else "no"
                ),
                "review_reasons": ";".join(reasons),
                "review_decision": (
                    "pending"
                    if priority in {"P0", "P1"}
                    else "not_required"
                ),
                "review_notes": "-",
            }
        )

        output.append(classified)

    return output


def classify_shell(
    rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Classify shell-script records."""

    output: list[dict[str, str]] = []

    for index, row in enumerate(rows, start=1):
        command = row.get(
            "command_preview",
            "",
        )

        scope = source_scope(
            row.get("file", "")
        )

        executable, family, confidence = detect_family(
            command,
            command,
        )

        operators = (
            row.get("has_pipe_or_redirection") == "yes"
            or has_shell_operators(command)
        )

        impact = impact_scope(
            family,
            scope,
        )

        priority = calculate_priority(
            record_type="shell",
            risk=row.get("risk", ""),
            family=family,
            scope=scope,
            impact=impact,
            shell="yes",
            check="unknown",
            command_kind="shell_line",
            command=command,
            operators=operators,
        )

        reasons = review_reasons(
            priority=priority,
            family=family,
            impact=impact,
            shell="yes",
            check="unknown",
            command_kind="shell_line",
            confidence=confidence,
        )

        classified = dict(row)

        classified.update(
            {
                "record_id": f"shell-{index:04d}",
                "record_type": "shell",
                "source_scope": scope,
                "detected_executable": executable,
                "functional_family": family,
                "classification_confidence": confidence,
                "impact_scope": impact,
                "priority": priority,
                "migration_strategy": migration_strategy(
                    family,
                    "yes",
                    operators,
                    "shell",
                ),
                "scientific_gate": scientific_gate(
                    impact
                ),
                "review_required": (
                    "yes"
                    if priority in {"P0", "P1"}
                    else "no"
                ),
                "review_reasons": ";".join(reasons),
                "review_decision": (
                    "pending"
                    if priority in {"P0", "P1"}
                    else "not_required"
                ),
                "review_notes": "-",
            }
        )

        output.append(classified)

    return output


def manual_review_rows(
    python_rows: list[dict[str, str]],
    shell_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Create a consolidated P0/P1 review queue."""

    selected = [
        row
        for row in python_rows + shell_rows
        if row["review_required"] == "yes"
    ]

    priority_order = {
        "P0": 0,
        "P1": 1,
        "P2": 2,
        "P3": 3,
    }

    return sorted(
        selected,
        key=lambda row: (
            priority_order.get(
                row["priority"],
                9,
            ),
            row["file"],
            int(row.get("line", "0")),
            row["record_id"],
        ),
    )


def top_file_counts(
    rows: list[dict[str, str]],
    limit: int = 20,
) -> list[tuple[str, int]]:
    """Return files with the most review records."""

    counts = Counter(
        row["file"]
        for row in rows
    )

    return counts.most_common(limit)


def write_markdown(
    path: Path,
    summary: dict[str, Any],
    review_rows: list[dict[str, str]],
) -> None:
    """Write a compact human-readable report."""

    lines = [
        "# External command classification",
        "",
        "## Scope",
        "",
        (
            "This classification is advisory and does not "
            "modify runtime behavior."
        ),
        "",
        "## Inventory",
        "",
        (
            f"- Python command calls: "
            f"{summary['python_record_count']}"
        ),
        (
            f"- Shell command lines: "
            f"{summary['shell_record_count']}"
        ),
        (
            f"- Manual review queue: "
            f"{summary['manual_review_count']}"
        ),
        "",
        "## Priorities",
        "",
    ]

    for priority, count in summary[
        "combined_priority_counts"
    ].items():
        lines.append(
            f"- `{priority}`: {count}"
        )

    lines.extend(
        [
            "",
            "## Functional families",
            "",
        ]
    )

    for family, count in summary[
        "combined_family_counts"
    ].items():
        lines.append(
            f"- `{family}`: {count}"
        )

    lines.extend(
        [
            "",
            "## Scientific validation gates",
            "",
        ]
    )

    for gate, count in summary[
        "scientific_gate_counts"
    ].items():
        lines.append(
            f"- `{gate}`: {count}"
        )

    lines.extend(
        [
            "",
            "## Files with the largest review queue",
            "",
            "| File | Records |",
            "|---|---:|",
        ]
    )

    for filename, count in top_file_counts(
        review_rows
    ):
        lines.append(
            f"| `{filename}` | {count} |"
        )

    if not review_rows:
        lines.append(
            "| — | 0 |"
        )

    lines.extend(
        [
            "",
            "## P0 review queue",
            "",
            "| ID | File | Line | Family | Strategy |",
            "|---|---|---:|---|---|",
        ]
    )

    p0_rows = [
        row
        for row in review_rows
        if row["priority"] == "P0"
    ]

    for row in p0_rows[:50]:
        lines.append(
            f"| `{row['record_id']}` "
            f"| `{row['file']}` "
            f"| {row['line']} "
            f"| `{row['functional_family']}` "
            f"| `{row['migration_strategy']}` |"
        )

    if not p0_rows:
        lines.append(
            "| — | — | — | No P0 record | — |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            (
                "P0 records should be reviewed before the "
                "common command runner is introduced. P1 "
                "records should be grouped by executable and "
                "scientific impact. P2 and P3 records can be "
                "migrated after the command runner contract "
                "is stable."
            ),
            "",
        ]
    )

    path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--python-calls",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--shell-commands",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    arguments = parser.parse_args()

    arguments.output.mkdir(
        parents=True,
        exist_ok=True,
    )

    python_source = read_tsv(
        arguments.python_calls
    )

    shell_source = read_tsv(
        arguments.shell_commands
    )

    python_rows = classify_python(
        python_source
    )

    shell_rows = classify_shell(
        shell_source
    )

    review_rows = manual_review_rows(
        python_rows,
        shell_rows,
    )

    python_fields = tuple(
        list(python_source[0].keys())
        if python_source
        else [
            "file",
            "line",
            "api",
            "command_kind",
            "command_preview",
            "literal_command",
            "shell",
            "check",
            "timeout",
            "cwd",
            "environment",
            "capture",
            "result_usage",
            "risk",
            "migration_bucket",
        ]
    ) + (
        "record_id",
        "record_type",
        "source_scope",
        "detected_executable",
        "functional_family",
        "classification_confidence",
        "impact_scope",
        "priority",
        "migration_strategy",
        "scientific_gate",
        "review_required",
        "review_reasons",
        "review_decision",
        "review_notes",
    )

    shell_fields = tuple(
        list(shell_source[0].keys())
        if shell_source
        else [
            "file",
            "line",
            "command_preview",
            "risk",
            "has_pipe_or_redirection",
        ]
    ) + (
        "record_id",
        "record_type",
        "source_scope",
        "detected_executable",
        "functional_family",
        "classification_confidence",
        "impact_scope",
        "priority",
        "migration_strategy",
        "scientific_gate",
        "review_required",
        "review_reasons",
        "review_decision",
        "review_notes",
    )

    review_fields = (
        "record_id",
        "record_type",
        "priority",
        "file",
        "line",
        "api",
        "command_preview",
        "literal_command",
        "source_scope",
        "detected_executable",
        "functional_family",
        "classification_confidence",
        "impact_scope",
        "migration_strategy",
        "scientific_gate",
        "review_reasons",
        "review_decision",
        "review_notes",
    )

    write_tsv(
        arguments.output
        / "classified-python-calls.tsv",
        python_rows,
        python_fields,
    )

    write_tsv(
        arguments.output
        / "classified-shell-commands.tsv",
        shell_rows,
        shell_fields,
    )

    write_tsv(
        arguments.output
        / "manual-review.tsv",
        review_rows,
        review_fields,
    )

    combined = python_rows + shell_rows

    summary = {
        "phase": "6.2-external-command-classification",
        "python_record_count": len(python_rows),
        "shell_record_count": len(shell_rows),
        "combined_record_count": len(combined),
        "manual_review_count": len(review_rows),
        "python_priority_counts": count_by(
            python_rows,
            "priority",
        ),
        "shell_priority_counts": count_by(
            shell_rows,
            "priority",
        ),
        "combined_priority_counts": count_by(
            combined,
            "priority",
        ),
        "combined_family_counts": count_by(
            combined,
            "functional_family",
        ),
        "combined_scope_counts": count_by(
            combined,
            "source_scope",
        ),
        "combined_impact_counts": count_by(
            combined,
            "impact_scope",
        ),
        "migration_strategy_counts": count_by(
            combined,
            "migration_strategy",
        ),
        "scientific_gate_counts": count_by(
            combined,
            "scientific_gate",
        ),
        "classification_confidence_counts": count_by(
            combined,
            "classification_confidence",
        ),
        "unknown_family_count": sum(
            row["functional_family"] == "unknown"
            for row in combined
        ),
    }

    (
        arguments.output
        / "summary.json"
    ).write_text(
        json.dumps(
            summary,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    write_markdown(
        arguments.output
        / "classification.md",
        summary,
        review_rows,
    )

    print(
        f"python_record_count="
        f"{summary['python_record_count']}"
    )

    print(
        f"shell_record_count="
        f"{summary['shell_record_count']}"
    )

    print(
        f"manual_review_count="
        f"{summary['manual_review_count']}"
    )

    print(
        f"unknown_family_count="
        f"{summary['unknown_family_count']}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
