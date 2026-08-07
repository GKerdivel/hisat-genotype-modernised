"""Contract for legacy genotyping process execution."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_legacy.py"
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


class LegacyGenotypingRunnerTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        tree = ast.parse(
            SOURCE.read_text(
                encoding="utf-8",
            ),
            filename=str(SOURCE),
        )

        functions = [
            node
            for node in tree.body
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name
            == "perform_genotyping"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one perform_genotyping()."
            )

        cls.function = functions[0]

    def execution_calls(self):
        return [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(node, ast.Call)
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id
            == "genotype_cmd"
            and dotted_name(
                node.func
            ) in {
                "subprocess.Popen",
                "spawn_command",
            }
        ]

    def test_genotype_uses_spawn_command(
        self,
    ):
        calls = self.execution_calls()

        self.assertEqual(
            len(calls),
            1,
        )

        self.assertEqual(
            dotted_name(calls[0].func),
            "spawn_command",
        )

    def test_default_stream_contract_is_preserved(
        self,
    ):
        call = self.execution_calls()[0]

        self.assertEqual(
            call.keywords,
            [],
        )

    def test_communicate_is_preserved(
        self,
    ):
        calls = [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(node, ast.Call)
            and dotted_name(
                node.func
            )
            == "genotype_proc.communicate"
        ]

        self.assertEqual(
            len(calls),
            1,
        )

        self.assertLess(
            self.execution_calls()[0].lineno,
            calls[0].lineno,
        )

    def test_returncode_remains_unchecked(
        self,
    ):
        refs = [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(
                node,
                ast.Attribute,
            )
            and node.attr
            == "returncode"
            and dotted_name(
                node.value
            )
            == "genotype_proc"
        ]

        self.assertEqual(
            refs,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
