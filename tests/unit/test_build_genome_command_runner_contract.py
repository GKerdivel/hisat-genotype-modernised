"""Contract tests for build-genome blocking commands."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

BUILD_GENOME = (
    SOURCE_ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_build_genome.py"
)


def dotted_name(
    node: ast.AST | None,
) -> str:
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
    call: ast.Call,
    name: str,
) -> ast.AST | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


class BuildGenomeCommandRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = BUILD_GENOME.read_text(
            encoding="utf-8",
        )

        cls.tree = ast.parse(
            cls.source,
            filename=str(BUILD_GENOME),
        )

        functions = [
            node
            for node in cls.tree.body
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name
            == "build_genotype_genome"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one "
                "build_genotype_genome()."
            )

        cls.function = functions[0]

    def calls_for(
        self,
        command: str,
    ) -> list[ast.Call]:
        return [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(node, ast.Call)
            and dotted_name(node.func)
            in {
                "subprocess.call",
                "run_command",
            }
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id == command
        ]

    def test_target_commands_use_runner(
        self,
    ) -> None:
        for command in (
            "index_cmd",
            "build_cmd",
        ):
            with self.subTest(
                command=command,
            ):
                calls = self.calls_for(
                    command
                )

                self.assertEqual(
                    len(calls),
                    1,
                )

                self.assertEqual(
                    dotted_name(
                        calls[0].func
                    ),
                    "run_command",
                )

    def test_target_commands_are_unchecked(
        self,
    ) -> None:
        for command in (
            "index_cmd",
            "build_cmd",
        ):
            call = self.calls_for(
                command
            )[0]

            check = keyword_value(
                call,
                "check",
            )

            self.assertIsInstance(
                check,
                ast.Constant,
            )

            self.assertIs(
                check.value,
                False,
            )

    def test_faidx_keeps_default_streams(
        self,
    ) -> None:
        call = self.calls_for(
            "index_cmd"
        )[0]

        self.assertIsNone(
            keyword_value(
                call,
                "stdout",
            )
        )

        self.assertIsNone(
            keyword_value(
                call,
                "stderr",
            )
        )

    def test_builder_keeps_devnull_streams(
        self,
    ) -> None:
        call = self.calls_for(
            "build_cmd"
        )[0]

        for name in (
            "stdout",
            "stderr",
        ):
            with self.subTest(
                stream=name,
            ):
                value = keyword_value(
                    call,
                    name,
                )

                self.assertIsInstance(
                    value,
                    ast.Call,
                )

                self.assertEqual(
                    dotted_name(
                        value.func
                    ),
                    "open",
                )

                self.assertTrue(
                    value.args
                )

                self.assertIsInstance(
                    value.args[0],
                    ast.Constant,
                )

                self.assertEqual(
                    value.args[0].value,
                    "/dev/null",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
