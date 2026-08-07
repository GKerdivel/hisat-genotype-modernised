"""Contracts for external commands in call-variants."""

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
            and node.name
            == "samtools_caller"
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
        execution_apis = {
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
            if isinstance(
                node,
                ast.Call,
            )
            and dotted_name(
                node.func
            ) in execution_apis
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id
            == command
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
                calls = (
                    self.external_calls_for(
                        command
                    )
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

                check = keyword_value(
                    calls[0],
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

    def test_pipeline_uses_spawn_runner(
        self,
    ) -> None:
        for command in (
            "bcf_call_cmd_in",
            "bcf_call_cmd_out",
        ):
            with self.subTest(
                command=command,
            ):
                calls = (
                    self.external_calls_for(
                        command
                    )
                )

                self.assertEqual(
                    len(calls),
                    1,
                )

                self.assertEqual(
                    dotted_name(
                        calls[0].func
                    ),
                    "spawn_command",
                )

    def test_pipeline_stream_wiring(
        self,
    ) -> None:
        producer = self.external_calls_for(
            "bcf_call_cmd_in"
        )[0]

        consumer = self.external_calls_for(
            "bcf_call_cmd_out"
        )[0]

        self.assertEqual(
            dotted_name(
                keyword_value(
                    producer,
                    "stdout",
                )
            ),
            "subprocess.PIPE",
        )

        self.assertEqual(
            dotted_name(
                keyword_value(
                    consumer,
                    "stdin",
                )
            ),
            "bcf_in.stdout",
        )

        self.assertIsNone(
            keyword_value(
                producer,
                "stdin",
            )
        )

        self.assertIsNone(
            keyword_value(
                consumer,
                "stdout",
            )
        )

        for call in (
            producer,
            consumer,
        ):
            self.assertIsNone(
                keyword_value(
                    call,
                    "stderr",
                )
            )

            self.assertIsNone(
                keyword_value(
                    call,
                    "text",
                )
            )

            self.assertIsNone(
                keyword_value(
                    call,
                    "universal_newlines",
                )
            )

    def test_pipeline_launch_order(
        self,
    ) -> None:
        producer = self.external_calls_for(
            "bcf_call_cmd_in"
        )[0]

        consumer = self.external_calls_for(
            "bcf_call_cmd_out"
        )[0]

        self.assertLess(
            producer.lineno,
            consumer.lineno,
        )

    def test_pipeline_keeps_historical_lifecycle(
        self,
    ) -> None:
        forbidden = set()

        for process in (
            "bcf_in",
            "bcf_out",
        ):
            forbidden.update(
                {
                    f"{process}.wait",
                    f"{process}.communicate",
                    f"{process}.poll",
                    f"{process}.terminate",
                    f"{process}.kill",
                    f"{process}.stdin.close",
                    f"{process}.stdout.close",
                    f"{process}.stderr.close",
                }
            )

        observed = []

        for node in ast.walk(
            self.function
        ):
            if isinstance(
                node,
                ast.Call,
            ):
                name = dotted_name(
                    node.func
                )

                if name in forbidden:
                    observed.append(
                        name
                    )

        self.assertEqual(
            observed,
            [],
        )

        returncodes = [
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
            ) in {
                "bcf_in",
                "bcf_out",
            }
        ]

        self.assertEqual(
            returncodes,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
