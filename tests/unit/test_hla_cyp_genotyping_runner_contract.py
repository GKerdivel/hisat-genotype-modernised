"""Contracts for legacy HLA/CYP genotyping setup processes."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "etc"
    / "hisatgenotype_hla_cyp.py"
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


def keyword_value(call, name):
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


def is_devnull_open(node):
    return (
        isinstance(node, ast.Call)
        and dotted_name(node.func) == "open"
        and node.args
        and isinstance(
            node.args[0],
            ast.Constant,
        )
        and node.args[0].value == "/dev/null"
    )


class HlaCypGenotypingRunnerTests(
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
            and node.name == "genotyping"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one genotyping()."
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
            and node.args[0].id in {
                "extract_cmd",
                "build_cmd",
            }
            and dotted_name(node.func)
            in {
                "subprocess.Popen",
                "spawn_command",
            }
        ]

    def test_five_commands_use_spawn_command(
        self,
    ):
        calls = self.execution_calls()

        self.assertEqual(
            len(calls),
            5,
        )

        self.assertTrue(
            all(
                dotted_name(call.func)
                == "spawn_command"
                for call in calls
            )
        )

        names = [
            call.args[0].id
            for call in calls
        ]

        self.assertEqual(
            names.count("extract_cmd"),
            2,
        )

        self.assertEqual(
            names.count("build_cmd"),
            3,
        )

    def test_stdout_contract_is_preserved(
        self,
    ):
        calls = self.execution_calls()

        self.assertEqual(
            sum(
                is_devnull_open(
                    keyword_value(
                        call,
                        "stdout",
                    )
                )
                for call in calls
            ),
            5,
        )

    def test_stderr_contract_is_preserved(
        self,
    ):
        calls = self.execution_calls()

        devnull = sum(
            is_devnull_open(
                keyword_value(
                    call,
                    "stderr",
                )
            )
            for call in calls
        )

        default = sum(
            keyword_value(
                call,
                "stderr",
            ) is None
            for call in calls
        )

        self.assertEqual(
            devnull,
            4,
        )

        self.assertEqual(
            default,
            1,
        )

    def test_no_new_stream_options(
        self,
    ):
        for call in self.execution_calls():
            for name in (
                "stdin",
                "text",
                "universal_newlines",
            ):
                self.assertIsNone(
                    keyword_value(
                        call,
                        name,
                    )
                )

    def test_communicate_lifecycle_is_preserved(
        self,
    ):
        communicate = [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(node, ast.Call)
            and dotted_name(node.func)
            == "proc.communicate"
        ]

        self.assertEqual(
            len(communicate),
            5,
        )

        spawn_lines = sorted(
            call.lineno
            for call in self.execution_calls()
        )

        communicate_lines = sorted(
            call.lineno
            for call in communicate
        )

        for index, spawn_line in enumerate(
            spawn_lines
        ):
            next_spawn = (
                spawn_lines[index + 1]
                if index + 1 < len(spawn_lines)
                else float("inf")
            )

            matching = [
                line
                for line in communicate_lines
                if spawn_line
                < line
                < next_spawn
            ]

            self.assertEqual(
                len(matching),
                1,
            )

    def test_return_codes_remain_unchecked(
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
            and node.attr == "returncode"
            and dotted_name(
                node.value
            ) == "proc"
        ]

        self.assertEqual(
            refs,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
