"""Contracts for legacy HLA/CYP BAM sort and indexing."""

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


class HlaCypBamRunnerTests(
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
            and node.name == "align_reads"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one align_reads()."
            )

        cls.function = functions[0]

    def command_calls(self):
        result = {}

        for node in ast.walk(
            self.function
        ):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            if not (
                node.args
                and isinstance(
                    node.args[0],
                    ast.Name,
                )
                and node.args[0].id
                in {
                    "bamsort_cmd",
                    "bamindex_cmd",
                }
            ):
                continue

            if dotted_name(
                node.func
            ) not in {
                "subprocess.Popen",
                "spawn_command",
            }:
                continue

            result.setdefault(
                node.args[0].id,
                [],
            ).append(node)

        return result

    def test_both_commands_use_spawn_command(
        self,
    ):
        calls = self.command_calls()

        self.assertEqual(
            set(calls),
            {
                "bamsort_cmd",
                "bamindex_cmd",
            },
        )

        for command in (
            "bamsort_cmd",
            "bamindex_cmd",
        ):
            with self.subTest(
                command=command,
            ):
                self.assertEqual(
                    len(calls[command]),
                    1,
                )

                self.assertEqual(
                    dotted_name(
                        calls[command][0].func
                    ),
                    "spawn_command",
                )

    def test_stream_contract_is_preserved(
        self,
    ):
        calls = self.command_calls()

        for command in (
            "bamsort_cmd",
            "bamindex_cmd",
        ):
            call = calls[
                command
            ][0]

            with self.subTest(
                command=command,
            ):
                self.assertTrue(
                    is_devnull_open(
                        keyword_value(
                            call,
                            "stderr",
                        )
                    )
                )

                for name in (
                    "stdin",
                    "stdout",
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
        observed = {
            dotted_name(
                node.func
            )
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
            in {
                "bamsort_proc.communicate",
                "bamindex_proc.communicate",
            }
        }

        self.assertEqual(
            observed,
            {
                "bamsort_proc.communicate",
                "bamindex_proc.communicate",
            },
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
            in {
                "bamsort_proc",
                "bamindex_proc",
            }
        ]

        self.assertEqual(
            refs,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
