#!/usr/bin/env python3
"""Inventory potentially unsafe top-level Python statements.

This is a static characterization tool. It does not import project modules
and does not modify the source tree.
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Iterable


PACKAGE_DIRECTORIES = (
    "hisatgenotype_modules",
    "hisatgenotype_tools",
)


def is_main_guard(node: ast.If) -> bool:
    """Return True for ``if __name__ == "__main__"`` blocks."""

    test = node.test

    if not isinstance(test, ast.Compare):
        return False

    if not isinstance(test.left, ast.Name):
        return False

    if test.left.id != "__name__":
        return False

    if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
        return False

    if len(test.comparators) != 1:
        return False

    comparator = test.comparators[0]

    return (
        isinstance(comparator, ast.Constant)
        and comparator.value == "__main__"
    )


def contains_call(node: ast.AST | None) -> bool:
    """Return whether an AST node contains a function call."""

    if node is None:
        return False

    return any(
        isinstance(child, ast.Call)
        for child in ast.walk(node)
    )


def short_source(
    source: str,
    node: ast.AST,
    *,
    maximum_length: int = 180,
) -> str:
    """Return a compact source representation for one node."""

    segment = ast.get_source_segment(source, node)

    if segment is None:
        segment = type(node).__name__

    segment = " ".join(segment.split())

    if len(segment) > maximum_length:
        segment = segment[: maximum_length - 3] + "..."

    return segment


def classify_statement(
    statement: ast.stmt,
) -> str | None:
    """Classify a potentially executable module-level statement."""

    if isinstance(
        statement,
        (
            ast.Import,
            ast.ImportFrom,
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.ClassDef,
            ast.Pass,
        ),
    ):
        return None

    if isinstance(statement, ast.If):
        if is_main_guard(statement):
            return None

        return "top_level_if"

    if isinstance(statement, ast.Expr):
        if isinstance(statement.value, ast.Constant):
            # Module docstring or another inert constant expression.
            return None

        if contains_call(statement.value):
            return "top_level_call"

        return "top_level_expression"

    if isinstance(statement, ast.Assign):
        if contains_call(statement.value):
            return "top_level_assignment_call"

        return None

    if isinstance(statement, ast.AnnAssign):
        if contains_call(statement.value):
            return "top_level_assignment_call"

        return None

    if isinstance(statement, ast.AugAssign):
        return "top_level_augmented_assignment"

    if isinstance(statement, (ast.For, ast.AsyncFor, ast.While)):
        return "top_level_loop"

    if isinstance(statement, (ast.With, ast.AsyncWith)):
        return "top_level_with"

    if isinstance(statement, ast.Try):
        return "top_level_try"

    if isinstance(statement, ast.Raise):
        return "top_level_raise"

    if isinstance(statement, (ast.Delete, ast.Global, ast.Nonlocal)):
        return "top_level_state_change"

    return f"top_level_{type(statement).__name__.lower()}"


def iter_python_files(source_root: Path) -> Iterable[Path]:
    """Yield Python files from the runtime packages."""

    for directory_name in PACKAGE_DIRECTORIES:
        directory = source_root / directory_name

        if not directory.is_dir():
            continue

        yield from sorted(directory.rglob("*.py"))


def audit_file(
    source_root: Path,
    path: Path,
) -> tuple[list[dict[str, object]], str | None]:
    """Audit one Python file."""

    relative_path = path.relative_to(source_root)
    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    try:
        tree = ast.parse(
            source,
            filename=str(relative_path),
        )
    except SyntaxError as error:
        return [], (
            f"{relative_path}:{error.lineno}:"
            f"{error.offset}: {error.msg}"
        )

    findings: list[dict[str, object]] = []

    for statement in tree.body:
        category = classify_statement(statement)

        if category is None:
            continue

        findings.append(
            {
                "file": str(relative_path),
                "line": getattr(statement, "lineno", 0),
                "category": category,
                "detail": short_source(source, statement),
            }
        )

    return findings, None


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory potentially executable module-level "
            "statements."
        )
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output directory for the TSV and JSON reports.",
    )

    arguments = parser.parse_args()

    source_root = Path(__file__).resolve().parents[1]
    output = arguments.output.resolve()

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    findings: list[dict[str, object]] = []
    syntax_errors: list[str] = []
    file_count = 0

    for path in iter_python_files(source_root):
        file_count += 1

        file_findings, syntax_error = audit_file(
            source_root,
            path,
        )

        findings.extend(file_findings)

        if syntax_error is not None:
            syntax_errors.append(syntax_error)

    findings.sort(
        key=lambda item: (
            str(item["file"]),
            int(item["line"]),
            str(item["category"]),
        )
    )

    with (output / "findings.tsv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "file",
                "line",
                "category",
                "detail",
            ),
            delimiter="\t",
        )

        writer.writeheader()
        writer.writerows(findings)

    category_counts = Counter(
        str(item["category"])
        for item in findings
    )

    summary = {
        "phase": "5.1-import-safety-audit",
        "source_root": str(source_root),
        "python_files": file_count,
        "finding_count": len(findings),
        "syntax_error_count": len(syntax_errors),
        "categories": dict(
            sorted(category_counts.items())
        ),
        "syntax_errors": syntax_errors,
    }

    (output / "summary.json").write_text(
        json.dumps(
            summary,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"source_root={source_root}")
    print(f"python_files={file_count}")
    print(f"finding_count={len(findings)}")
    print(f"syntax_error_count={len(syntax_errors)}")

    for category, count in sorted(category_counts.items()):
        print(f"{category}={count}")

    return 1 if syntax_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
