"""Contract tests for toolkit external-command dispatch."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

TOOLKIT_CLI = (
    SOURCE_ROOT
    / "hisatgenotype_modules"
    / "toolkit_cli.py"
)


def dotted_name(node: ast.AST | None) -> str:
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


def parent_map(
    tree: ast.AST,
) -> dict[ast.AST, ast.AST]:
    parents = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent

    return parents


def keyword_value(
    call: ast.Call,
    name: str,
) -> ast.AST | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


class ToolkitCommandRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = TOOLKIT_CLI.read_text(
            encoding="utf-8",
        )

        cls.tree = ast.parse(
            cls.source,
            filename=str(TOOLKIT_CLI),
        )

        functions = [
            node
            for node in cls.tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "main"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one main() function."
            )

        cls.main = functions[0]
        cls.parents = parent_map(cls.tree)

    def test_runner_is_imported(self) -> None:
        imports = [
            alias.name
            for node in self.tree.body
            if isinstance(node, ast.ImportFrom)
            and node.level == 1
            and node.module == "_command_runner"
            for alias in node.names
        ]

        self.assertIn(
            "run_command",
            imports,
        )

    def test_command_uses_unchecked_runner(self) -> None:
        direct = []
        runner = []

        for node in ast.walk(self.main):
            if not isinstance(node, ast.Call):
                continue

            if not (
                node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "command"
            ):
                continue

            api = dotted_name(node.func)

            if api == "subprocess.call":
                direct.append(node)

            if api == "run_command":
                runner.append(node)

        self.assertEqual(direct, [])
        self.assertEqual(len(runner), 1)

        call = runner[0]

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

    def test_integer_return_code_contract(self) -> None:
        calls = [
            node
            for node in ast.walk(self.main)
            if isinstance(node, ast.Call)
            and dotted_name(node.func)
            == "run_command"
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "command"
        ]

        self.assertEqual(len(calls), 1)

        call = calls[0]
        result = self.parents.get(call)

        self.assertIsInstance(
            result,
            ast.Attribute,
        )

        self.assertEqual(
            result.attr,
            "returncode",
        )

        assignment = self.parents.get(result)

        self.assertIsInstance(
            assignment,
            ast.Assign,
        )

        self.assertEqual(
            len(assignment.targets),
            1,
        )

        self.assertIsInstance(
            assignment.targets[0],
            ast.Name,
        )

        self.assertEqual(
            assignment.targets[0].id,
            "code",
        )

    def test_code_is_reported_and_returned(
        self,
    ) -> None:
        comparisons = [
            node
            for node in ast.walk(self.main)
            if isinstance(node, ast.Compare)
            and isinstance(node.left, ast.Name)
            and node.left.id == "code"
        ]

        returns = [
            node
            for node in ast.walk(self.main)
            if isinstance(node, ast.Return)
            and isinstance(node.value, ast.Name)
            and node.value.id == "code"
        ]

        self.assertTrue(comparisons)
        self.assertEqual(len(returns), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
