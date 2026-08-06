"""Characterize historical BAM-processing subprocess behavior."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

LEGACY_CLI = (
    "hisatgenotype_modules/"
    "_legacy_cli.py"
)

TYPING_COMMON = (
    "hisatgenotype_modules/"
    "hisatgenotype_typing_common.py"
)

LEGACY_TOOL = (
    "hisatgenotype_tools/"
    "hisatgenotype_legacy.py"
)

PROCESS_APIS = {
    "subprocess.Popen",
    "subprocess.call",
    "run_command",
    "spawn_command",
}


def dotted_name(node: ast.AST | None) -> str:
    """Return a dotted representation of an AST expression."""

    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)

        if prefix:
            return f"{prefix}.{node.attr}"

        return node.attr

    return ""


def load_module(
    relative_filename: str,
) -> ast.Module:
    """Parse one source module."""

    path = SOURCE_ROOT / relative_filename

    source = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    return ast.parse(
        source,
        filename=str(path),
    )


def find_function(
    tree: ast.Module,
    function_name: str,
) -> ast.FunctionDef:
    """Find one top-level function."""

    functions = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == function_name
    ]

    if len(functions) != 1:
        raise AssertionError(
            f"Expected one function named "
            f"{function_name}, found "
            f"{len(functions)}"
        )

    return functions[0]


def command_name(
    call: ast.Call,
) -> str:
    """Return the variable passed as the command argument."""

    if not call.args:
        return ""

    command = call.args[0]

    if isinstance(command, ast.Name):
        return command.id

    return ""


def process_calls(
    function: ast.FunctionDef,
    command_names: set[str],
) -> list[ast.Call]:
    """Return relevant subprocess calls in source order."""

    calls = [
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and dotted_name(node.func) in PROCESS_APIS
        and command_name(node) in command_names
    ]

    return sorted(
        calls,
        key=lambda node: node.lineno,
    )


def find_process_call(
    function: ast.FunctionDef,
    command: str,
) -> ast.Call:
    """Find exactly one subprocess call for one command."""

    calls = process_calls(
        function,
        {command},
    )

    if len(calls) != 1:
        raise AssertionError(
            f"Expected one process call for "
            f"{command}, found {len(calls)}"
        )

    return calls[0]


def parent_map(
    tree: ast.AST,
) -> dict[ast.AST, ast.AST]:
    """Build child-to-parent mappings."""

    parents = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent

    return parents


def assigned_name(
    tree: ast.Module,
    call: ast.Call,
) -> str:
    """Return the variable receiving a subprocess result."""

    parents = parent_map(tree)
    parent = parents.get(call)

    if (
        isinstance(parent, ast.Attribute)
        and parent.attr == "returncode"
    ):
        parent = parents.get(parent)

    if not isinstance(parent, ast.Assign):
        return ""

    if len(parent.targets) != 1:
        return ""

    target = parent.targets[0]

    if isinstance(target, ast.Name):
        return target.id

    return ""


def assignment_value(
    function: ast.FunctionDef,
    variable_name: str,
    before_line: int,
) -> ast.AST:
    """Return the latest value assigned before a process call."""

    assignments = []

    for node in ast.walk(function):
        if not isinstance(node, ast.Assign):
            continue

        if node.lineno > before_line:
            continue

        defines_variable = any(
            isinstance(target, ast.Name)
            and target.id == variable_name
            for target in node.targets
        )

        if defines_variable:
            assignments.append(node)

    if not assignments:
        raise AssertionError(
            f"No assignment found for "
            f"{variable_name}"
        )

    assignment = max(
        assignments,
        key=lambda node: node.lineno,
    )

    return assignment.value


def list_command(
    function: ast.FunctionDef,
    variable_name: str,
    before_line: int,
) -> ast.List:
    """Return a list-valued command assignment."""

    value = assignment_value(
        function,
        variable_name,
        before_line,
    )

    if not isinstance(value, ast.List):
        raise AssertionError(
            f"{variable_name} is not assigned "
            "from a list literal"
        )

    return value


def constant_value(
    node: ast.AST,
):
    """Return an AST constant value."""

    if isinstance(node, ast.Constant):
        return node.value

    return None


def keyword_value(
    call: ast.Call,
    keyword_name: str,
) -> ast.AST | None:
    """Return one subprocess keyword value."""

    for keyword in call.keywords:
        if keyword.arg == keyword_name:
            return keyword.value

    return None


def assert_shell_not_enabled(
    testcase: unittest.TestCase,
    call: ast.Call,
) -> None:
    """Assert that shell execution is not enabled."""

    shell = keyword_value(
        call,
        "shell",
    )

    testcase.assertTrue(
        shell is None
        or (
            isinstance(shell, ast.Constant)
            and shell.value is False
        )
    )


def communicate_lines(
    function: ast.FunctionDef,
    process_name: str,
) -> list[int]:
    """Return communicate() calls for one process."""

    lines = []

    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue

        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "communicate"
        ):
            continue

        if dotted_name(node.func.value) == process_name:
            lines.append(node.lineno)

    return sorted(lines)


def returncode_reference_count(
    function: ast.FunctionDef,
    process_name: str,
) -> int:
    """Count reads of one process returncode."""

    return sum(
        isinstance(node, ast.Attribute)
        and node.attr == "returncode"
        and dotted_name(node.value) == process_name
        for node in ast.walk(function)
    )


def loaded_name_count(
    function: ast.FunctionDef,
    variable_name: str,
) -> int:
    """Count reads of a local variable."""

    return sum(
        isinstance(node, ast.Name)
        and isinstance(node.ctx, ast.Load)
        and node.id == variable_name
        for node in ast.walk(function)
    )


def find_call_line(
    function: ast.FunctionDef,
    api_name: str,
) -> int:
    """Find one ordinary function call by dotted name."""

    lines = [
        node.lineno
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and dotted_name(node.func) == api_name
    ]

    if len(lines) != 1:
        raise AssertionError(
            f"Expected one call to {api_name}, "
            f"found {len(lines)}"
        )

    return lines[0]


class AlignmentProcessingContractTests(
    unittest.TestCase
):
    """Freeze the pre-migration BAM-processing contract."""

    def test_expected_seven_process_calls(
        self,
    ) -> None:
        expected = (
            (
                LEGACY_CLI,
                "index_bam",
                {"bamindex_cmd"},
                1,
            ),
            (
                TYPING_COMMON,
                "align_reads",
                {
                    "sambam_cmd",
                    "bamsort_cmd",
                    "bamindex_cmd",
                },
                3,
            ),
            (
                LEGACY_TOOL,
                "align_reads",
                {
                    "sambam_cmd",
                    "bamsort_cmd",
                },
                2,
            ),
            (
                LEGACY_TOOL,
                "index_bam",
                {"bamindex_cmd"},
                1,
            ),
        )

        total = 0

        for (
            filename,
            function_name,
            command_names,
            expected_count,
        ) in expected:
            tree = load_module(filename)
            function = find_function(
                tree,
                function_name,
            )

            calls = process_calls(
                function,
                command_names,
            )

            self.assertEqual(
                len(calls),
                expected_count,
                (
                    f"Unexpected process-call count in "
                    f"{filename}::{function_name}"
                ),
            )

            total += len(calls)

        self.assertEqual(total, 7)

    def test_index_helpers_use_unchecked_blocking_calls(
        self,
    ) -> None:
        targets = (
            LEGACY_CLI,
            LEGACY_TOOL,
        )

        for filename in targets:
            tree = load_module(filename)
            function = find_function(
                tree,
                "index_bam",
            )

            call = find_process_call(
                function,
                "bamindex_cmd",
            )

            self.assertEqual(
                dotted_name(call.func),
                "run_command",
            )

            check_value = keyword_value(
                call,
                "check",
            )

            self.assertIsInstance(
                check_value,
                ast.Constant,
            )

            self.assertIs(
                check_value.value,
                False,
            )

            parents = parent_map(tree)
            result_attribute = parents.get(call)

            self.assertIsInstance(
                result_attribute,
                ast.Attribute,
            )

            self.assertEqual(
                result_attribute.attr,
                "returncode",
            )

            assert_shell_not_enabled(
                self,
                call,
            )

            process_name = assigned_name(
                tree,
                call,
            )

            self.assertEqual(
                process_name,
                "bamindex_proc",
            )

            self.assertEqual(
                loaded_name_count(
                    function,
                    process_name,
                ),
                0,
            )

            self.assertEqual(
                returncode_reference_count(
                    function,
                    process_name,
                ),
                0,
            )

            command = list_command(
                function,
                "bamindex_cmd",
                call.lineno,
            )

            self.assertEqual(
                len(command.elts),
                3,
            )

            self.assertEqual(
                constant_value(command.elts[0]),
                "samtools",
            )

            self.assertEqual(
                constant_value(command.elts[1]),
                "index",
            )

            self.assertIsInstance(
                command.elts[2],
                ast.Name,
            )

            self.assertEqual(
                command.elts[2].id,
                "bam_fname",
            )

    def test_active_pipeline_order_and_lifecycle(
        self,
    ) -> None:
        tree = load_module(TYPING_COMMON)
        function = find_function(
            tree,
            "align_reads",
        )

        sambam = find_process_call(
            function,
            "sambam_cmd",
        )

        bamsort = find_process_call(
            function,
            "bamsort_cmd",
        )

        bamindex = find_process_call(
            function,
            "bamindex_cmd",
        )

        self.assertEqual(
            dotted_name(sambam.func),
            "spawn_command",
        )

        self.assertEqual(
            dotted_name(bamsort.func),
            "spawn_command",
        )

        self.assertEqual(
            dotted_name(bamindex.func),
            "spawn_command",
        )

        for call in (
            sambam,
            bamsort,
            bamindex,
        ):
            assert_shell_not_enabled(
                self,
                call,
            )

        self.assertEqual(
            dotted_name(
                keyword_value(
                    sambam,
                    "stdin",
                )
            ),
            "align_proc.stdout",
        )

        text_mode = keyword_value(
            sambam,
            "text",
        )

        self.assertIsInstance(
            text_mode,
            ast.Constant,
        )

        self.assertIs(
            text_mode.value,
            True,
        )

        self.assertIsNone(
            keyword_value(
                sambam,
                "universal_newlines",
            )
        )

        sambam_name = assigned_name(
            tree,
            sambam,
        )

        bamsort_name = assigned_name(
            tree,
            bamsort,
        )

        bamindex_name = assigned_name(
            tree,
            bamindex,
        )

        sambam_wait = communicate_lines(
            function,
            sambam_name,
        )

        bamsort_wait = communicate_lines(
            function,
            bamsort_name,
        )

        bamindex_wait = communicate_lines(
            function,
            bamindex_name,
        )

        self.assertEqual(
            len(sambam_wait),
            1,
        )

        self.assertEqual(
            len(bamsort_wait),
            1,
        )

        self.assertEqual(
            len(bamindex_wait),
            1,
        )

        remove_line = find_call_line(
            function,
            "_remove_file_compat",
        )

        self.assertLess(
            sambam.lineno,
            sambam_wait[0],
        )

        self.assertLess(
            sambam_wait[0],
            bamsort.lineno,
        )

        self.assertLess(
            bamsort.lineno,
            bamsort_wait[0],
        )

        self.assertLess(
            bamsort_wait[0],
            bamindex.lineno,
        )

        self.assertLess(
            bamindex.lineno,
            bamindex_wait[0],
        )

        self.assertLess(
            bamindex_wait[0],
            remove_line,
        )

    def test_legacy_pipeline_order_is_preserved(
        self,
    ) -> None:
        tree = load_module(LEGACY_TOOL)
        function = find_function(
            tree,
            "align_reads",
        )

        sambam = find_process_call(
            function,
            "sambam_cmd",
        )

        bamsort = find_process_call(
            function,
            "bamsort_cmd",
        )

        self.assertEqual(
            dotted_name(sambam.func),
            "subprocess.Popen",
        )

        self.assertEqual(
            dotted_name(bamsort.func),
            "run_command",
        )

        check_value = keyword_value(
            bamsort,
            "check",
        )

        self.assertIsInstance(
            check_value,
            ast.Constant,
        )

        self.assertIs(
            check_value.value,
            False,
        )

        parents = parent_map(tree)
        result_attribute = parents.get(
            bamsort,
        )

        self.assertIsInstance(
            result_attribute,
            ast.Attribute,
        )

        self.assertEqual(
            result_attribute.attr,
            "returncode",
        )

        assert_shell_not_enabled(
            self,
            sambam,
        )

        assert_shell_not_enabled(
            self,
            bamsort,
        )

        self.assertEqual(
            dotted_name(
                keyword_value(
                    sambam,
                    "stdin",
                )
            ),
            "align_proc.stdout",
        )

        sambam_name = assigned_name(
            tree,
            sambam,
        )

        sambam_wait = communicate_lines(
            function,
            sambam_name,
        )

        self.assertEqual(
            len(sambam_wait),
            1,
        )

        remove_line = find_call_line(
            function,
            "os.remove",
        )

        index_line = find_call_line(
            function,
            "index_bam",
        )

        self.assertLess(
            sambam.lineno,
            sambam_wait[0],
        )

        self.assertLess(
            sambam_wait[0],
            bamsort.lineno,
        )

        self.assertLess(
            bamsort.lineno,
            remove_line,
        )

        self.assertLess(
            remove_line,
            index_line,
        )

        sort_result = assigned_name(
            tree,
            bamsort,
        )

        self.assertEqual(
            sort_result,
            "bamsort_proc",
        )

        self.assertEqual(
            loaded_name_count(
                function,
                sort_result,
            ),
            0,
        )

    def test_command_argv_shapes_are_preserved(
        self,
    ) -> None:
        common_tree = load_module(
            TYPING_COMMON
        )

        common = find_function(
            common_tree,
            "align_reads",
        )

        sambam_call = find_process_call(
            common,
            "sambam_cmd",
        )

        sambam_command = list_command(
            common,
            "sambam_cmd",
            sambam_call.lineno,
        )

        self.assertEqual(
            [
                constant_value(element)
                for element
                in sambam_command.elts
            ],
            [
                "samtools",
                "view",
                "-bS",
                "-",
            ],
        )

        sort_call = find_process_call(
            common,
            "bamsort_cmd",
        )

        sort_command = list_command(
            common,
            "bamsort_cmd",
            sort_call.lineno,
        )

        self.assertEqual(
            len(sort_command.elts),
            5,
        )

        self.assertEqual(
            constant_value(
                sort_command.elts[0]
            ),
            "samtools",
        )

        self.assertEqual(
            constant_value(
                sort_command.elts[1]
            ),
            "sort",
        )

        self.assertIsInstance(
            sort_command.elts[2],
            ast.BinOp,
        )

        self.assertEqual(
            constant_value(
                sort_command.elts[3]
            ),
            "-o",
        )

        self.assertEqual(
            dotted_name(
                sort_command.elts[4]
            ),
            "out_fname",
        )

        legacy_tree = load_module(
            LEGACY_TOOL
        )

        legacy = find_function(
            legacy_tree,
            "align_reads",
        )

        legacy_sort_call = find_process_call(
            legacy,
            "bamsort_cmd",
        )

        legacy_sort = list_command(
            legacy,
            "bamsort_cmd",
            legacy_sort_call.lineno,
        )

        self.assertEqual(
            len(legacy_sort.elts),
            9,
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[0]
            ),
            "samtools",
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[1]
            ),
            "sort",
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[2]
            ),
            "--threads",
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[4]
            ),
            "-m",
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[5]
            ),
            "1536M",
        )

        self.assertEqual(
            dotted_name(
                legacy_sort.elts[6]
            ),
            "unsorted_bam_fname",
        )

        self.assertEqual(
            constant_value(
                legacy_sort.elts[7]
            ),
            "-o",
        )

        self.assertEqual(
            dotted_name(
                legacy_sort.elts[8]
            ),
            "bam_fname",
        )

    def test_return_codes_are_not_inspected(
        self,
    ) -> None:
        targets = (
            (
                LEGACY_CLI,
                "index_bam",
                {"bamindex_cmd"},
            ),
            (
                TYPING_COMMON,
                "align_reads",
                {
                    "sambam_cmd",
                    "bamsort_cmd",
                    "bamindex_cmd",
                },
            ),
            (
                LEGACY_TOOL,
                "align_reads",
                {
                    "sambam_cmd",
                    "bamsort_cmd",
                },
            ),
            (
                LEGACY_TOOL,
                "index_bam",
                {"bamindex_cmd"},
            ),
        )

        for (
            filename,
            function_name,
            command_names,
        ) in targets:
            tree = load_module(filename)
            function = find_function(
                tree,
                function_name,
            )

            for call in process_calls(
                function,
                command_names,
            ):
                process_name = assigned_name(
                    tree,
                    call,
                )

                self.assertEqual(
                    returncode_reference_count(
                        function,
                        process_name,
                    ),
                    0,
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
