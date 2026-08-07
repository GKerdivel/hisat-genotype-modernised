"""Contract tests for call-variants blocking commands."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

CALL_VARIANTS = (
    SOURCE_ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_call_variants.py"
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


class CallVariantsRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = CALL_VARIANTS.read_text(
            encoding="utf-8",
        )

        cls.tree = ast.parse(
            cls.source,
            filename=str(CALL_VARIANTS),
        )

        functions = [
            node
            for node in cls.tree.body
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name == "samtools_caller"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one samtools_caller()."
            )

        cls.function = functions[0]

    def external_calls_for(
        self,
        command: str,
    ) -> list[ast.Call]:
        allowed = {
            "subprocess.call",
            "subprocess.Popen",
            "run_command",
            "spawn_command",
        }

        return [
            node
            for node in ast.walk(
                self.function
            )
            if isinstance(node, ast.Call)
            and dotted_name(node.func)
            in allowed
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id == command
        ]

    def test_blocking_commands_use_runner(
        self,
    ) -> None:
        for command in (
            "sort_cmd",
            "genome_index_cmd",
        ):
            with self.subTest(
                command=command,
            ):
                calls = self.external_calls_for(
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

    def test_blocking_commands_remain_unchecked(
        self,
    ) -> None:
        for command in (
            "sort_cmd",
            "genome_index_cmd",
        ):
            call = self.external_calls_for(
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

    def test_commands_keep_default_streams(
        self,
    ) -> None:
        for command in (
            "sort_cmd",
            "genome_index_cmd",
        ):
            call = self.external_calls_for(
                command
            )[0]

            for stream in (
                "stdin",
                "stdout",
                "stderr",
            ):
                with self.subTest(
                    command=command,
                    stream=stream,
                ):
                    self.assertIsNone(
                        keyword_value(
                            call,
                            stream,
                        )
                    )

    def test_bcftools_pipeline_is_deferred(
        self,
    ) -> None:
        bcf_in = self.external_calls_for(
            "bcf_call_cmd_in"
        )

        bcf_out = self.external_calls_for(
            "bcf_call_cmd_out"
        )

        self.assertEqual(
            len(bcf_in),
            1,
        )

        self.assertEqual(
            len(bcf_out),
            1,
        )

        self.assertEqual(
            dotted_name(
                bcf_in[0].func
            ),
            "subprocess.Popen",
        )

        self.assertEqual(
            dotted_name(
                bcf_out[0].func
            ),
            "subprocess.Popen",
        )

        stdout = keyword_value(
            bcf_in[0],
            "stdout",
        )

        self.assertEqual(
            dotted_name(stdout),
            "subprocess.PIPE",
        )

        stdin = keyword_value(
            bcf_out[0],
            "stdin",
        )

        self.assertEqual(
            dotted_name(stdin),
            "bcf_in.stdout",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
