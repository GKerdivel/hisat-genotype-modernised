"""Characterization tests for historical gzip streaming processes.

These tests describe the existing subprocess contract before migration.
They do not assert that the historical lifecycle is ideal.
"""

from __future__ import annotations

import ast
import unittest
from dataclasses import dataclass
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Target:
    """Expected gzip subprocess contract for one function."""

    filename: str
    function_name: str
    gzip_calls: int
    stdin_closes: int
    text_mode: bool


TARGETS = (
    Target(
        filename=(
            "hisatgenotype_modules/"
            "_legacy_cli.py"
        ),
        function_name="reads_from_bam",
        gzip_calls=3,
        stdin_closes=2,
        text_mode=True,
    ),
    Target(
        filename=(
            "hisatgenotype_modules/"
            "hisatgenotype_typing_process.py"
        ),
        function_name="work",
        gzip_calls=6,
        stdin_closes=4,
        text_mode=True,
    ),
    Target(
        filename=(
            "hisatgenotype_tools/"
            "hisatgenotype_legacy.py"
        ),
        function_name="extract_reads",
        gzip_calls=3,
        stdin_closes=2,
        text_mode=True,
    ),
)


def dotted_name(node: ast.AST) -> str:
    """Return a dotted name for Name and Attribute nodes."""

    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)

        if prefix:
            return f"{prefix}.{node.attr}"

        return node.attr

    return ""


def keyword_value(
    call: ast.Call,
    name: str,
) -> ast.AST | None:
    """Return one keyword value from a call."""

    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


def literal_value(
    node: ast.AST | None,
):
    """Return a literal constant or None."""

    if isinstance(node, ast.Constant):
        return node.value

    return None


def is_gzip_popen(node: ast.AST) -> bool:
    """Return whether a node is Popen(["gzip"], ...)."""

    if not isinstance(node, ast.Call):
        return False

    if dotted_name(node.func) not in {
        "subprocess.Popen",
        "Popen",
        "spawn_command",
    }:
        return False

    if not node.args:
        return False

    command = node.args[0]

    if not isinstance(
        command,
        (
            ast.List,
            ast.Tuple,
        ),
    ):
        return False

    return (
        len(command.elts) == 1
        and isinstance(
            command.elts[0],
            ast.Constant,
        )
        and command.elts[0].value == "gzip"
    )


def find_target_function(
    target: Target,
) -> tuple[str, ast.FunctionDef]:
    """Load the target function containing gzip calls."""

    path = SOURCE_ROOT / target.filename

    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    tree = ast.parse(
        source,
        filename=str(path),
    )

    candidates = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == target.function_name
    ]

    candidates.sort(
        key=lambda function: sum(
            is_gzip_popen(node)
            for node in ast.walk(function)
        ),
        reverse=True,
    )

    if not candidates:
        raise AssertionError(
            f"Function not found: "
            f"{target.filename}::{target.function_name}"
        )

    return source, candidates[0]


def gzip_calls(
    function: ast.FunctionDef,
) -> list[ast.Call]:
    """Return gzip Popen calls in source order."""

    calls = [
        node
        for node in ast.walk(function)
        if is_gzip_popen(node)
    ]

    return sorted(
        calls,
        key=lambda call: call.lineno,
    )


def is_subprocess_pipe(
    node: ast.AST | None,
) -> bool:
    """Return whether a node refers to subprocess.PIPE."""

    return dotted_name(node) in {
        "subprocess.PIPE",
        "PIPE",
    }


def is_open_call(
    node: ast.AST | None,
) -> bool:
    """Return whether a node is an open() call."""

    return (
        isinstance(node, ast.Call)
        and dotted_name(node.func)
        in {
            "open",
            "io.open",
        }
    )


def open_mode(
    node: ast.AST | None,
):
    """Return the positional or keyword open mode."""

    if not isinstance(node, ast.Call):
        return None

    if len(node.args) >= 2:
        return literal_value(node.args[1])

    return literal_value(
        keyword_value(node, "mode")
    )


def open_path_source(
    source: str,
    node: ast.AST | None,
) -> str:
    """Return the source expression of an open path."""

    if not (
        isinstance(node, ast.Call)
        and node.args
    ):
        return ""

    return (
        ast.get_source_segment(
            source,
            node.args[0],
        )
        or ast.unparse(node.args[0])
    )


def writes_to_gzip_path(
    source: str,
    function: ast.FunctionDef,
    stdout: ast.AST | None,
) -> bool:
    """Return whether stdout resolves to a gzip output path."""

    if not (
        isinstance(stdout, ast.Call)
        and stdout.args
    ):
        return False

    path_node = stdout.args[0]

    path_source = (
        ast.get_source_segment(
            source,
            path_node,
        )
        or ast.unparse(path_node)
    )

    if ".gz" in path_source:
        return True

    if not (
        isinstance(path_node, ast.Subscript)
        and isinstance(path_node.value, ast.Name)
        and path_node.value.id == "read_fnames"
    ):
        return False

    definitions = []

    for node in ast.walk(function):
        if not isinstance(node, ast.Assign):
            continue

        defines_read_fnames = any(
            isinstance(target, ast.Name)
            and target.id == "read_fnames"
            for target in node.targets
        )

        if not defines_read_fnames:
            continue

        value_source = (
            ast.get_source_segment(
                source,
                node.value,
            )
            or ast.unparse(node.value)
        ).strip()

        if value_source in {
            "[]",
            "list()",
        }:
            continue

        definitions.append(value_source)

    return (
        bool(definitions)
        and all(
            ".gz" in definition
            for definition in definitions
        )
    )


def stdin_close_count(
    function: ast.FunctionDef,
) -> int:
    """Count calls shaped as <process>.stdin.close()."""

    count = 0

    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue

        close = node.func

        if not (
            isinstance(close, ast.Attribute)
            and close.attr == "close"
        ):
            continue

        stream = close.value

        if (
            isinstance(stream, ast.Attribute)
            and stream.attr == "stdin"
        ):
            count += 1

    return count


def lifecycle_methods(
    function: ast.FunctionDef,
) -> list[str]:
    """Return explicit subprocess lifecycle methods."""

    methods = []

    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue

        if not isinstance(
            node.func,
            ast.Attribute,
        ):
            continue

        if node.func.attr in {
            "wait",
            "communicate",
            "poll",
            "terminate",
            "kill",
        }:
            methods.append(node.func.attr)

    return methods


def returncode_count(
    function: ast.FunctionDef,
) -> int:
    """Count returncode attribute reads."""

    return sum(
        isinstance(node, ast.Attribute)
        and node.attr == "returncode"
        for node in ast.walk(function)
    )


class GzipStreamContractTests(unittest.TestCase):
    """Freeze the existing gzip subprocess structure."""

    def test_expected_gzip_calls_are_present(
        self,
    ) -> None:
        total = 0

        for target in TARGETS:
            _, function = find_target_function(
                target
            )

            calls = gzip_calls(function)

            self.assertEqual(
                len(calls),
                target.gzip_calls,
                (
                    f"Unexpected gzip call count in "
                    f"{target.filename}::"
                    f"{target.function_name}"
                ),
            )

            total += len(calls)

        self.assertEqual(total, 12)

    def test_all_gzip_calls_use_streaming_io(
        self,
    ) -> None:
        for target in TARGETS:
            source, function = (
                find_target_function(target)
            )

            for call in gzip_calls(function):
                stdin = keyword_value(
                    call,
                    "stdin",
                )

                stdout = keyword_value(
                    call,
                    "stdout",
                )

                stderr = keyword_value(
                    call,
                    "stderr",
                )

                self.assertTrue(
                    is_subprocess_pipe(stdin),
                    (
                        f"gzip stdin is not PIPE at "
                        f"{target.filename}:"
                        f"{call.lineno}"
                    ),
                )

                self.assertTrue(
                    is_open_call(stdout),
                    (
                        f"gzip stdout is not open() at "
                        f"{target.filename}:"
                        f"{call.lineno}"
                    ),
                )

                self.assertEqual(
                    open_mode(stdout),
                    "w",
                )

                self.assertTrue(
                    writes_to_gzip_path(
                        source,
                        function,
                        stdout,
                    ),
                    (
                        "gzip stdout does not resolve "
                        "to a .gz path at "
                        f"{target.filename}:"
                        f"{call.lineno}"
                    ),
                )

                self.assertTrue(
                    is_open_call(stderr),
                )

                self.assertEqual(
                    literal_value(
                        stderr.args[0]
                    ),
                    "/dev/null",
                )

                self.assertEqual(
                    open_mode(stderr),
                    "w",
                )

    def test_typing_process_uses_common_runner(
        self,
    ) -> None:
        for target in TARGETS:
            _, function = find_target_function(
                target
            )

            apis = {
                dotted_name(call.func)
                for call in gzip_calls(function)
            }

            self.assertEqual(
                apis,
                {"spawn_command"},
            )

    def test_text_mode_matches_historical_split(
        self,
    ) -> None:
        for target in TARGETS:
            _, function = find_target_function(
                target
            )

            for call in gzip_calls(function):
                universal_newlines = (
                    literal_value(
                        keyword_value(
                            call,
                            "universal_newlines",
                        )
                    )
                )

                text = literal_value(
                    keyword_value(
                        call,
                        "text",
                    )
                )

                if target.text_mode:
                    self.assertIsNone(
                        universal_newlines
                    )

                    self.assertIs(
                        text,
                        True,
                    )
                else:
                    self.assertIsNone(
                        universal_newlines
                    )

                    self.assertIsNone(text)

    def test_legacy_write_helpers_send_text_strings(
        self,
    ) -> None:
        legacy_targets = [
            target
            for target in TARGETS
            if not target.filename.endswith(
                "hisatgenotype_typing_process.py"
            )
        ]

        self.assertEqual(
            len(legacy_targets),
            2,
        )

        for target in legacy_targets:
            _, function = find_target_function(
                target
            )

            helper_functions = [
                node
                for node in ast.walk(function)
                if isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == "write_read"
            ]

            self.assertEqual(
                len(helper_functions),
                1,
                (
                    "Expected one nested write_read "
                    f"helper in {target.filename}"
                ),
            )

            write_arguments = []

            for node in ast.walk(
                helper_functions[0]
            ):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                if not (
                    isinstance(
                        node.func,
                        ast.Attribute,
                    )
                    and node.func.attr == "write"
                    and node.args
                ):
                    continue

                write_arguments.append(
                    node.args[0]
                )

            self.assertGreater(
                len(write_arguments),
                0,
            )

            for argument in write_arguments:
                self.assertIsInstance(
                    argument,
                    (
                        ast.Constant,
                        ast.BinOp,
                    ),
                    (
                        "Historical gzip helpers must "
                        "write text expressions."
                    ),
                )

                if isinstance(
                    argument,
                    ast.Constant,
                ):
                    self.assertIsInstance(
                        argument.value,
                        str,
                    )

    def test_stdin_close_structure_is_preserved(
        self,
    ) -> None:
        for target in TARGETS:
            _, function = find_target_function(
                target
            )

            self.assertEqual(
                stdin_close_count(function),
                target.stdin_closes,
                (
                    f"Unexpected stdin close count in "
                    f"{target.filename}::"
                    f"{target.function_name}"
                ),
            )

    def test_gzip_return_codes_are_checked_after_eof(
        self,
    ) -> None:
        observed_counts = []

        for target in TARGETS:
            _source, function = find_target_function(
                target
            )

            checks = [
                node
                for node in ast.walk(
                    function
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and isinstance(
                        node.func,
                        ast.Name,
                    )
                    and node.func.id
                    == "check_process_returncode"
                    and len(
                        node.args
                    ) == 1
                    and isinstance(
                        node.args[0],
                        ast.Name,
                    )
                    and node.args[0].id
                    in {
                        "gzip1_proc",
                        "gzip2_proc",
                    }
                )
            ]

            # Return-code inspection must stay
            # centralized in the shared runner.
            direct_reads = [
                node
                for node in ast.walk(
                    function
                )
                if (
                    isinstance(
                        node,
                        ast.Attribute,
                    )
                    and node.attr
                    == "returncode"
                    and isinstance(
                        node.value,
                        ast.Name,
                    )
                    and node.value.id
                    in {
                        "gzip1_proc",
                        "gzip2_proc",
                    }
                )
            ]

            self.assertEqual(
                direct_reads,
                [],
            )

            observed_counts.append(
                len(checks)
            )

        # Dynamic finalization topology:
        #
        # _legacy_cli.reads_from_bam       -> 2
        # typing_process.extract_reads.work -> 4
        # legacy.extract_reads             -> 2
        #
        # Exact file/function mapping is tested by
        # test_gzip_return_code_hardening_contract.
        self.assertEqual(
            sorted(
                observed_counts
            ),
            [
                2,
                2,
                4,
            ],
        )

        self.assertEqual(
            sum(
                observed_counts
            ),
            8,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
