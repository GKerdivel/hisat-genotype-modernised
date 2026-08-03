#!/usr/bin/env python3
"""Inventory external command execution without modifying runtime code."""

from __future__ import annotations

import argparse
import ast
import csv
import json
import re
import shlex
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


EXCLUDED_DIRECTORIES = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".venv",
    "venv",
    "build",
    "dist",
    "__pycache__",
    ".pytest_cache",
    "artifacts",
}

PYTHON_APIS = {
    "os.system",
    "os.popen",
    "subprocess.run",
    "subprocess.call",
    "subprocess.check_call",
    "subprocess.check_output",
    "subprocess.Popen",
    "subprocess.getoutput",
    "subprocess.getstatusoutput",
    "asyncio.create_subprocess_exec",
    "asyncio.create_subprocess_shell",
    "commands.getoutput",
    "commands.getstatusoutput",
}

SHELL_APIS = {
    "os.system",
    "os.popen",
    "subprocess.getoutput",
    "subprocess.getstatusoutput",
    "asyncio.create_subprocess_shell",
    "commands.getoutput",
    "commands.getstatusoutput",
}

CHECKED_APIS = {
    "subprocess.check_call",
    "subprocess.check_output",
}

FILESYSTEM_COMMANDS = {
    "cat",
    "chmod",
    "cp",
    "cut",
    "dirname",
    "echo",
    "find",
    "grep",
    "head",
    "ln",
    "mkdir",
    "mv",
    "paste",
    "printf",
    "readlink",
    "rm",
    "sed",
    "sort",
    "tail",
    "tee",
    "touch",
    "tr",
    "wc",
}

SHELL_OPERATOR_PATTERN = re.compile(
    r"(\|\||&&|[|><;`]|\$\()"
)


def compact(text: str, limit: int = 240) -> str:
    """Collapse whitespace and limit a diagnostic preview."""

    value = " ".join(text.split())

    if len(value) <= limit:
        return value

    return value[: limit - 3] + "..."


def raw_name(node: ast.AST) -> str:
    """Return the dotted name represented by an AST node."""

    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = raw_name(node.value)

        if prefix:
            return f"{prefix}.{node.attr}"

        return node.attr

    return ""


def collect_aliases(tree: ast.AST) -> dict[str, str]:
    """Collect import aliases used to invoke subprocess APIs."""

    aliases: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = alias.asname or alias.name.split(".", 1)[0]
                aliases[local_name] = alias.name

        elif isinstance(node, ast.ImportFrom):
            if not node.module:
                continue

            for alias in node.names:
                if alias.name == "*":
                    continue

                local_name = alias.asname or alias.name
                aliases[local_name] = (
                    f"{node.module}.{alias.name}"
                )

    return aliases


def resolve_name(
    node: ast.AST,
    aliases: dict[str, str],
) -> str:
    """Resolve the imported name used by a call."""

    name = raw_name(node)

    if not name:
        return ""

    first, separator, remainder = name.partition(".")

    if first not in aliases:
        return name

    resolved = aliases[first]

    if separator:
        return f"{resolved}.{remainder}"

    return resolved


def source_segment(
    source: str,
    node: ast.AST | None,
) -> str:
    """Return a compact representation of an AST node."""

    if node is None:
        return ""

    segment = ast.get_source_segment(source, node)

    if segment is None:
        try:
            segment = ast.unparse(node)
        except Exception:
            segment = node.__class__.__name__

    return compact(segment)


def expression_kind(node: ast.AST | None) -> str:
    """Classify how a command expression is built."""

    if node is None:
        return "missing"

    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            return "literal_string"

        return "literal"

    if isinstance(node, (ast.List, ast.Tuple)):
        if all(
            isinstance(element, ast.Constant)
            and isinstance(element.value, str)
            for element in node.elts
        ):
            return "literal_argv"

        return "dynamic_argv"

    if isinstance(node, ast.JoinedStr):
        return "f_string"

    if isinstance(node, ast.BinOp):
        return "concatenated"

    if isinstance(node, (ast.Name, ast.Attribute)):
        return "variable"

    if isinstance(node, ast.Call):
        return "generated"

    return node.__class__.__name__.lower()


def literal_command(node: ast.AST | None) -> str:
    """Extract a literal command when possible."""

    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            return node.value

    if isinstance(node, (ast.List, ast.Tuple)):
        values = []

        for element in node.elts:
            if not (
                isinstance(element, ast.Constant)
                and isinstance(element.value, str)
            ):
                return ""

            values.append(element.value)

        return shlex.join(values)

    return ""


def command_node(call: ast.Call) -> ast.AST | None:
    """Return the argument containing the external command."""

    if call.args:
        return call.args[0]

    for keyword in call.keywords:
        if keyword.arg in {
            "args",
            "cmd",
            "command",
        }:
            return keyword.value

    return None


def keyword_node(
    call: ast.Call,
    name: str,
) -> ast.AST | None:
    """Find one keyword argument."""

    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


def boolean_state(
    call: ast.Call,
    name: str,
    default: str,
) -> str:
    """Classify a boolean keyword."""

    node = keyword_node(call, name)

    if node is None:
        return default

    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, bool)
    ):
        return "yes" if node.value else "no"

    return "dynamic"


def present_state(
    call: ast.Call,
    *names: str,
) -> str:
    """Report whether one of several keywords is present."""

    for name in names:
        if keyword_node(call, name) is not None:
            return "yes"

    return "no"


def result_usage(
    call: ast.Call,
    parents: dict[ast.AST, ast.AST],
) -> str:
    """Describe how the call result is consumed."""

    parent = parents.get(call)

    if isinstance(parent, ast.Expr):
        return "discarded"

    if isinstance(
        parent,
        (
            ast.Assign,
            ast.AnnAssign,
            ast.NamedExpr,
        ),
    ):
        return "assigned"

    if isinstance(parent, ast.Return):
        return "returned"

    if isinstance(
        parent,
        (
            ast.Compare,
            ast.If,
            ast.While,
            ast.Assert,
        ),
    ):
        return "checked"

    if isinstance(parent, ast.withitem):
        return "context_manager"

    if isinstance(parent, ast.Call):
        return "nested"

    return "other"


def shell_mode(
    api: str,
    call: ast.Call,
) -> str:
    """Determine whether a shell is involved."""

    if api in SHELL_APIS:
        return "yes"

    if api == "asyncio.create_subprocess_exec":
        return "no"

    return boolean_state(
        call,
        "shell",
        default="no",
    )


def check_mode(
    api: str,
    call: ast.Call,
) -> str:
    """Describe return-code checking provided by the API."""

    if api in CHECKED_APIS:
        return "yes"

    if api == "subprocess.run":
        return boolean_state(
            call,
            "check",
            default="no",
        )

    if api in {
        "subprocess.Popen",
        "asyncio.create_subprocess_exec",
        "asyncio.create_subprocess_shell",
    }:
        return "manual"

    return "no"


def first_command_token(
    literal: str,
) -> str:
    """Return the executable token from a literal command."""

    if not literal:
        return ""

    try:
        tokens = shlex.split(literal)
    except ValueError:
        return ""

    if not tokens:
        return ""

    return Path(tokens[0]).name


def migration_bucket(
    shell: str,
    literal: str,
    expression: str,
) -> str:
    """Assign a preliminary migration family."""

    has_shell_operators = bool(
        SHELL_OPERATOR_PATTERN.search(
            literal or expression
        )
    )

    executable = first_command_token(literal)

    if (
        executable in FILESYSTEM_COMMANDS
        and not has_shell_operators
    ):
        return "filesystem_api_candidate"

    if shell == "yes" and has_shell_operators:
        return "explicit_pipeline_or_shell"

    if shell == "no":
        return "argv_runner_candidate"

    return "manual_review"


def risk_level(
    api: str,
    shell: str,
    kind: str,
    check: str,
    usage: str,
) -> str:
    """Calculate a conservative preliminary risk level."""

    if shell in {"yes", "dynamic"}:
        return "high"

    if api in {
        "os.system",
        "os.popen",
        "subprocess.call",
    }:
        return "high"

    if check == "no" and usage == "discarded":
        return "high"

    if kind not in {
        "literal_string",
        "literal_argv",
    }:
        return "medium"

    if check in {"no", "manual"}:
        return "medium"

    return "low"


def scan_python_file(
    path: Path,
    source_root: Path,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Inventory external process calls in one Python file."""

    relative = path.relative_to(source_root).as_posix()
    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    try:
        tree = ast.parse(
            source,
            filename=str(path),
        )
    except SyntaxError as error:
        return [], [
            {
                "file": relative,
                "line": str(error.lineno or 0),
                "message": compact(str(error)),
            }
        ]

    aliases = collect_aliases(tree)

    parents = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }

    findings: list[dict[str, str]] = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        api = resolve_name(
            node.func,
            aliases,
        )

        if api not in PYTHON_APIS:
            continue

        command = command_node(node)
        expression = source_segment(
            source,
            command,
        )
        literal = literal_command(command)
        kind = expression_kind(command)
        shell = shell_mode(api, node)
        check = check_mode(api, node)
        usage = result_usage(node, parents)

        findings.append(
            {
                "file": relative,
                "line": str(node.lineno),
                "api": api,
                "command_kind": kind,
                "command_preview": expression,
                "literal_command": compact(literal),
                "shell": shell,
                "check": check,
                "timeout": present_state(
                    node,
                    "timeout",
                ),
                "cwd": present_state(
                    node,
                    "cwd",
                ),
                "environment": present_state(
                    node,
                    "env",
                ),
                "capture": present_state(
                    node,
                    "capture_output",
                    "stdout",
                    "stderr",
                ),
                "result_usage": usage,
                "risk": risk_level(
                    api,
                    shell,
                    kind,
                    check,
                    usage,
                ),
                "migration_bucket": migration_bucket(
                    shell,
                    literal,
                    expression,
                ),
            }
        )

    return findings, []


def logical_shell_lines(
    path: Path,
) -> Iterable[tuple[int, str]]:
    """Yield joined shell lines with their starting line number."""

    pending: list[str] = []
    start_line = 0

    for number, raw_line in enumerate(
        path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines(),
        start=1,
    ):
        stripped = raw_line.strip()

        if not pending:
            start_line = number

        if stripped.endswith("\\"):
            pending.append(
                stripped[:-1].rstrip()
            )
            continue

        pending.append(stripped)

        logical = " ".join(
            part
            for part in pending
            if part
        )

        pending = []

        if logical:
            yield start_line, logical

    if pending:
        yield start_line, " ".join(pending)


def shell_line_risk(command: str) -> str:
    """Classify a shell-script command line."""

    high_patterns = (
        r"(^|\s)eval(\s|$)",
        r"(^|\s)(ba)?sh\s+-c(\s|$)",
        r"`[^`]+`",
        r"curl\b.*\|\s*(ba)?sh\b",
        r"wget\b.*\|\s*(ba)?sh\b",
    )

    if any(
        re.search(pattern, command)
        for pattern in high_patterns
    ):
        return "high"

    if SHELL_OPERATOR_PATTERN.search(command):
        return "medium"

    return "low"


def scan_shell_file(
    path: Path,
    source_root: Path,
) -> list[dict[str, str]]:
    """Inventory executable lines from a shell script."""

    relative = path.relative_to(source_root).as_posix()
    findings: list[dict[str, str]] = []

    structural = re.compile(
        r"^(then|else|elif|fi|do|done|esac|\{|\})$"
    )

    function_header = re.compile(
        r"^[A-Za-z_][A-Za-z0-9_]*\s*\(\)\s*\{?$"
    )

    assignment_only = re.compile(
        r"^(export\s+|local\s+|readonly\s+)?"
        r"[A-Za-z_][A-Za-z0-9_]*=.*$"
    )

    for line_number, command in logical_shell_lines(path):
        if not command:
            continue

        if command.startswith("#"):
            continue

        if structural.match(command):
            continue

        if function_header.match(command):
            continue

        if (
            assignment_only.match(command)
            and " " not in command.split("=", 1)[0]
        ):
            continue

        findings.append(
            {
                "file": relative,
                "line": str(line_number),
                "command_preview": compact(command),
                "risk": shell_line_risk(command),
                "has_pipe_or_redirection": (
                    "yes"
                    if SHELL_OPERATOR_PATTERN.search(command)
                    else "no"
                ),
            }
        )

    return findings


def included_path(
    path: Path,
    source_root: Path,
    include_tests: bool,
) -> bool:
    """Determine whether a source file belongs to the audit."""

    relative_parts = path.relative_to(source_root).parts

    if any(
        part in EXCLUDED_DIRECTORIES
        for part in relative_parts
    ):
        return False

    if (
        not include_tests
        and relative_parts
        and relative_parts[0] == "tests"
    ):
        return False

    return True


def write_tsv(
    path: Path,
    rows: list[dict[str, str]],
    fieldnames: tuple[str, ...],
) -> None:
    """Write a deterministic tab-separated inventory."""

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

        for row in sorted(
            rows,
            key=lambda item: (
                item.get("file", ""),
                int(item.get("line", "0")),
                item.get("api", ""),
            ),
        ):
            writer.writerow(row)


def count_by(
    rows: list[dict[str, str]],
    field: str,
) -> dict[str, int]:
    """Return sorted counts for one inventory field."""

    counts = Counter(
        row.get(field, "")
        for row in rows
    )

    return dict(
        sorted(counts.items())
    )


def write_markdown(
    path: Path,
    summary: dict[str, Any],
    python_rows: list[dict[str, str]],
    shell_rows: list[dict[str, str]],
) -> None:
    """Write a human-readable inventory summary."""

    high_risk_python = [
        row
        for row in python_rows
        if row["risk"] == "high"
    ]

    high_risk_shell = [
        row
        for row in shell_rows
        if row["risk"] == "high"
    ]

    lines = [
        "# External command execution inventory",
        "",
        "## Scope",
        "",
        (
            "This inventory is generated without changing "
            "runtime behavior."
        ),
        "",
        "## Summary",
        "",
        f"- Python files scanned: {summary['python_files_scanned']}",
        f"- Shell files scanned: {summary['shell_files_scanned']}",
        f"- Python process calls: {summary['python_call_count']}",
        f"- Shell command lines: {summary['shell_command_count']}",
        f"- Python syntax errors: {summary['syntax_error_count']}",
        "",
        "### Python APIs",
        "",
    ]

    for api, count in summary["python_api_counts"].items():
        lines.append(f"- `{api}`: {count}")

    lines.extend(
        [
            "",
            "### Preliminary Python risk levels",
            "",
        ]
    )

    for risk, count in summary["python_risk_counts"].items():
        lines.append(f"- `{risk}`: {count}")

    lines.extend(
        [
            "",
            "## High-risk Python calls",
            "",
            "| File | Line | API | Command |",
            "|---|---:|---|---|",
        ]
    )

    for row in high_risk_python:
        command = row["command_preview"].replace(
            "|",
            "\\|",
        )

        lines.append(
            f"| `{row['file']}` | {row['line']} | "
            f"`{row['api']}` | `{command}` |"
        )

    if not high_risk_python:
        lines.append(
            "| — | — | — | No high-risk Python call found |"
        )

    lines.extend(
        [
            "",
            "## High-risk shell lines",
            "",
            "| File | Line | Command |",
            "|---|---:|---|",
        ]
    )

    for row in high_risk_shell:
        command = row["command_preview"].replace(
            "|",
            "\\|",
        )

        lines.append(
            f"| `{row['file']}` | {row['line']} | "
            f"`{command}` |"
        )

    if not high_risk_shell:
        lines.append(
            "| — | — | No high-risk shell line found |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            (
                "Risk levels and migration buckets are "
                "preliminary heuristics. Each call must be "
                "reviewed before refactoring."
            ),
            "",
        ]
    )

    path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def audit_source_root(
    source_root: Path,
    output: Path,
    include_tests: bool = False,
) -> dict[str, Any]:
    """Run the external-command inventory."""

    source_root = source_root.resolve()
    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    python_rows: list[dict[str, str]] = []
    shell_rows: list[dict[str, str]] = []
    syntax_errors: list[dict[str, str]] = []

    python_files = []
    shell_files = []

    for path in sorted(source_root.rglob("*")):
        if not path.is_file():
            continue

        if not included_path(
            path,
            source_root,
            include_tests,
        ):
            continue

        if path.suffix == ".py":
            python_files.append(path)

        elif path.suffix in {
            ".sh",
            ".bash",
        }:
            shell_files.append(path)

    for path in python_files:
        findings, errors = scan_python_file(
            path,
            source_root,
        )

        python_rows.extend(findings)
        syntax_errors.extend(errors)

    for path in shell_files:
        shell_rows.extend(
            scan_shell_file(
                path,
                source_root,
            )
        )

    write_tsv(
        output / "python-calls.tsv",
        python_rows,
        (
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
        ),
    )

    write_tsv(
        output / "shell-commands.tsv",
        shell_rows,
        (
            "file",
            "line",
            "command_preview",
            "risk",
            "has_pipe_or_redirection",
        ),
    )

    write_tsv(
        output / "syntax-errors.tsv",
        syntax_errors,
        (
            "file",
            "line",
            "message",
        ),
    )

    summary = {
        "phase": "6.1-external-command-inventory",
        "source_root": str(source_root),
        "include_tests": include_tests,
        "python_files_scanned": len(python_files),
        "shell_files_scanned": len(shell_files),
        "python_call_count": len(python_rows),
        "shell_command_count": len(shell_rows),
        "syntax_error_count": len(syntax_errors),
        "python_api_counts": count_by(
            python_rows,
            "api",
        ),
        "python_risk_counts": count_by(
            python_rows,
            "risk",
        ),
        "python_command_kind_counts": count_by(
            python_rows,
            "command_kind",
        ),
        "python_shell_mode_counts": count_by(
            python_rows,
            "shell",
        ),
        "python_check_mode_counts": count_by(
            python_rows,
            "check",
        ),
        "python_migration_bucket_counts": count_by(
            python_rows,
            "migration_bucket",
        ),
        "shell_risk_counts": count_by(
            shell_rows,
            "risk",
        ),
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

    write_markdown(
        output / "inventory.md",
        summary,
        python_rows,
        shell_rows,
    )

    return summary


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source-root",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--include-tests",
        action="store_true",
    )

    arguments = parser.parse_args()

    summary = audit_source_root(
        source_root=arguments.source_root,
        output=arguments.output,
        include_tests=arguments.include_tests,
    )

    print(
        f"python_files_scanned="
        f"{summary['python_files_scanned']}"
    )

    print(
        f"shell_files_scanned="
        f"{summary['shell_files_scanned']}"
    )

    print(
        f"python_call_count="
        f"{summary['python_call_count']}"
    )

    print(
        f"shell_command_count="
        f"{summary['shell_command_count']}"
    )

    print(
        f"syntax_error_count="
        f"{summary['syntax_error_count']}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
