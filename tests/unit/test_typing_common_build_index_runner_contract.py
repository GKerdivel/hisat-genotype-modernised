"""Contracts for index builders in typing_common."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    SOURCE_ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py"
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


def keyword_value(
    call,
    name,
):
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


def is_devnull_open(node):
    return (
        isinstance(node, ast.Call)
        and dotted_name(node.func)
        == "open"
        and node.args
        and isinstance(
            node.args[0],
            ast.Constant,
        )
        and node.args[0].value
        == "/dev/null"
    )


class BuildIndexRunnerContractTests(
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

        functions = [
            node
            for node in cls.tree.body
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name
            == "build_index_if_not_exists"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one "
                "build_index_if_not_exists()."
            )

        cls.function = functions[0]

        cls.builders = [
            node
            for node in ast.walk(
                cls.function
            )
            if isinstance(
                node,
                ast.Call,
            )
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id
            == "build_cmd"
            and dotted_name(
                node.func
            ) in {
                "subprocess.Popen",
                "spawn_command",
            }
        ]

    def test_three_builders_use_spawn_command(
        self,
    ):
        self.assertEqual(
            len(self.builders),
            3,
        )

        self.assertTrue(
            all(
                dotted_name(
                    call.func
                )
                == "spawn_command"
                for call in self.builders
            )
        )

    def test_all_builders_keep_devnull_stdout(
        self,
    ):
        for call in self.builders:
            self.assertTrue(
                is_devnull_open(
                    keyword_value(
                        call,
                        "stdout",
                    )
                )
            )

    def test_stderr_contract_is_preserved(
        self,
    ):
        stderr = [
            keyword_value(
                call,
                "stderr",
            )
            for call in self.builders
        ]

        self.assertEqual(
            sum(
                is_devnull_open(
                    value
                )
                for value in stderr
            ),
            2,
        )

        self.assertEqual(
            sum(
                value is None
                for value in stderr
            ),
            1,
        )

    def test_communicate_lifecycle_is_preserved(
        self,
    ):
        calls = [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(
                node,
                ast.Call,
            )
            and dotted_name(
                node.func
            )
            == "proc.communicate"
        ]

        self.assertEqual(
            len(calls),
            3,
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
            and node.attr
            == "returncode"
            and dotted_name(
                node.value
            )
            == "proc"
        ]

        self.assertEqual(
            refs,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
