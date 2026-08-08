"""Contracts for Clustal Omega runner migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_extract_RBG.py"
)

EXPECTED = {
    "run_clustalo": "--full",
    "run_clustalo_pile": "--pileup",
}


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(
            node.value
        )

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


class ClustaloRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(
            SOURCE.read_text(
                encoding="utf-8",
            ),
            filename=str(SOURCE),
        )

        cls.functions = {
            node.name: node
            for node in cls.tree.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name in EXPECTED
        }

    def test_both_functions_exist(self):
        self.assertEqual(
            set(self.functions),
            set(EXPECTED),
        )

    def test_historical_os_system_is_gone(
        self,
    ):
        for name, function in (
            self.functions.items()
        ):
            calls = [
                node
                for node in ast.walk(function)
                if isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == "os.system"
            ]

            self.assertEqual(
                calls,
                [],
                name,
            )

    def test_each_function_uses_runner_once(
        self,
    ):
        for name, function in (
            self.functions.items()
        ):
            calls = [
                node
                for node in ast.walk(function)
                if isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == "run_command"
            ]

            self.assertEqual(
                len(calls),
                1,
                name,
            )

            call = calls[0]

            self.assertEqual(
                len(call.args),
                1,
                name,
            )

            self.assertIsInstance(
                call.args[0],
                ast.Name,
            )

            self.assertEqual(
                call.args[0].id,
                "cmd",
            )

    def test_check_false_is_preserved(
        self,
    ):
        for name, function in (
            self.functions.items()
        ):
            call = next(
                node
                for node in ast.walk(function)
                if isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == "run_command"
            )

            checks = [
                keyword.value
                for keyword in call.keywords
                if keyword.arg == "check"
            ]

            self.assertEqual(
                len(checks),
                1,
                name,
            )

            self.assertIsInstance(
                checks[0],
                ast.Constant,
            )

            self.assertIs(
                checks[0].value,
                False,
            )

    def test_no_stream_or_shell_options_added(
        self,
    ):
        forbidden = {
            "stdin",
            "stdout",
            "stderr",
            "text",
            "shell",
        }

        for name, function in (
            self.functions.items()
        ):
            call = next(
                node
                for node in ast.walk(function)
                if isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == "run_command"
            )

            names = {
                keyword.arg
                for keyword in call.keywords
            }

            self.assertFalse(
                names & forbidden,
                name,
            )

    def test_command_is_explicit_argv(
        self,
    ):
        for name, mode in EXPECTED.items():
            function = self.functions[
                name
            ]

            assignments = [
                node
                for node in function.body
                if isinstance(
                    node,
                    ast.Assign,
                )
                and any(
                    isinstance(
                        target,
                        ast.Name,
                    )
                    and target.id == "cmd"
                    for target in node.targets
                )
            ]

            self.assertEqual(
                len(assignments),
                1,
                name,
            )

            value = assignments[0].value

            self.assertIsInstance(
                value,
                ast.List,
            )

            rendered = ast.unparse(
                value
            )

            for token in (
                "clustalo",
                mode,
                "--outfmt=msf",
                "--threads=1",
                "--force",
                "in_file",
                "out_file",
            ):
                self.assertIn(
                    token,
                    rendered,
                    name,
                )

    def test_run_command_is_imported(
        self,
    ):
        imports = [
            node
            for node in self.tree.body
            if isinstance(
                node,
                ast.ImportFrom,
            )
            and node.module
            == (
                "hisatgenotype_modules."
                "_command_runner"
            )
            and any(
                alias.name
                == "run_command"
                for alias in node.names
            )
        ]

        self.assertTrue(
            imports,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
