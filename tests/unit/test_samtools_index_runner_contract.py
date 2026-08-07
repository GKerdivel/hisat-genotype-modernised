"""Contracts for migrated samtools index commands."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

FILES = (
    ROOT / "etc" / "hisatgenotype_hla_cyp.py",
    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_core.py",
)


def dotted_name(node):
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


def is_alignment_fname(node):
    return (
        isinstance(node, ast.Name)
        and node.id == "alignment_fname"
    )


def is_historical(call):
    if dotted_name(call.func) != "os.system":
        return False

    if len(call.args) != 1:
        return False

    arg = call.args[0]

    return (
        isinstance(arg, ast.BinOp)
        and isinstance(arg.op, ast.Mod)
        and isinstance(arg.left, ast.Constant)
        and arg.left.value == "samtools index %s"
        and is_alignment_fname(arg.right)
    )


def is_runner_call(call):
    if dotted_name(call.func) != "run_command":
        return False

    if len(call.args) != 1:
        return False

    command = call.args[0]

    return (
        isinstance(command, ast.List)
        and len(command.elts) == 3
        and isinstance(
            command.elts[0],
            ast.Constant,
        )
        and command.elts[0].value
        == "samtools"
        and isinstance(
            command.elts[1],
            ast.Constant,
        )
        and command.elts[1].value
        == "index"
        and is_alignment_fname(
            command.elts[2]
        )
    )


class SamtoolsIndexRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.trees = {
            path: ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )
            for path in FILES
        }

    def runner_calls(self, tree):
        return [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and is_runner_call(node)
        ]

    def test_no_historical_shell_index_remains(
        self,
    ):
        for path, tree in self.trees.items():
            historical = [
                node
                for node in ast.walk(tree)
                if isinstance(
                    node,
                    ast.Call,
                )
                and is_historical(node)
            ]

            self.assertEqual(
                historical,
                [],
                path,
            )

    def test_one_runner_index_per_file(
        self,
    ):
        for path, tree in self.trees.items():
            self.assertEqual(
                len(
                    self.runner_calls(tree)
                ),
                1,
                path,
            )

    def test_check_false_is_preserved(
        self,
    ):
        for path, tree in self.trees.items():
            call = self.runner_calls(
                tree
            )[0]

            checks = [
                keyword.value
                for keyword
                in call.keywords
                if keyword.arg == "check"
            ]

            self.assertEqual(
                len(checks),
                1,
                path,
            )

            self.assertIsInstance(
                checks[0],
                ast.Constant,
            )

            self.assertIs(
                checks[0].value,
                False,
            )

    def test_no_stream_redirection_added(
        self,
    ):
        for path, tree in self.trees.items():
            call = self.runner_calls(
                tree
            )[0]

            names = {
                keyword.arg
                for keyword
                in call.keywords
            }

            self.assertFalse(
                names
                & {
                    "stdin",
                    "stdout",
                    "stderr",
                    "text",
                },
                path,
            )

    def test_run_command_is_imported(
        self,
    ):
        for path, tree in self.trees.items():
            imports = [
                node
                for node in tree.body
                if isinstance(
                    node,
                    ast.ImportFrom,
                )
                and node.module
                == (
                    "hisatgenotype_modules."
                    "_command_runner"
                )
            ]

            self.assertEqual(
                len(imports),
                1,
                path,
            )

            names = {
                alias.name
                for alias
                in imports[0].names
            }

            self.assertIn(
                "run_command",
                names,
                path,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
