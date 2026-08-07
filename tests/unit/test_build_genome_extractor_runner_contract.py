"""Contracts for build-genome extractor processes."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    SOURCE_ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_build_genome.py"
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


class BuildGenomeExtractorRunnerTests(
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
            == "build_genotype_genome"
        ]

        if len(functions) != 1:
            raise AssertionError(
                "Expected one "
                "build_genotype_genome()."
            )

        cls.function = functions[0]

        cls.extractors = [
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
            == "extract_cmd"
            and dotted_name(
                node.func
            ) in {
                "subprocess.Popen",
                "spawn_command",
            }
        ]

    def test_two_extractors_use_spawn_command(
        self,
    ):
        self.assertEqual(
            len(self.extractors),
            2,
        )

        self.assertTrue(
            all(
                dotted_name(
                    call.func
                )
                == "spawn_command"
                for call in self.extractors
            )
        )

    def test_extractors_keep_devnull_streams(
        self,
    ):
        for call in self.extractors:
            with self.subTest(
                line=call.lineno,
            ):
                self.assertTrue(
                    is_devnull_open(
                        keyword_value(
                            call,
                            "stdout",
                        )
                    )
                )

                self.assertTrue(
                    is_devnull_open(
                        keyword_value(
                            call,
                            "stderr",
                        )
                    )
                )

                self.assertIsNone(
                    keyword_value(
                        call,
                        "stdin",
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

    def test_communicate_lifecycle_is_preserved(
        self,
    ):
        communicate = [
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

        extractor_lines = sorted(
            call.lineno
            for call in self.extractors
        )

        communicate_lines = sorted(
            call.lineno
            for call in communicate
        )

        for index, extractor_line in enumerate(
            extractor_lines
        ):
            next_extractor = (
                extractor_lines[index + 1]
                if index + 1
                < len(extractor_lines)
                else float("inf")
            )

            matching = [
                line
                for line in communicate_lines
                if extractor_line
                < line
                < next_extractor
            ]

            self.assertGreaterEqual(
                len(matching),
                1,
            )

    def test_check_files_contract_is_preserved(
        self,
    ):
        observed = []

        for node in ast.walk(
            self.function
        ):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            if dotted_name(
                node.func
            ) != "typing_common.check_files":
                continue

            if not (
                node.args
                and isinstance(
                    node.args[0],
                    ast.Name,
                )
            ):
                continue

            name = node.args[0].id

            if name in {
                "CLINVAR_fnames",
                "commonvar_fnames",
            }:
                observed.append(name)

        self.assertEqual(
            observed.count(
                "CLINVAR_fnames"
            ),
            2,
        )

        self.assertEqual(
            observed.count(
                "commonvar_fnames"
            ),
            2,
        )

    def test_each_extraction_is_checked_after_communicate(
        self,
    ):
        extractor_lines = sorted(
            call.lineno
            for call in self.extractors
        )

        communicate_lines = sorted(
            node.lineno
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
        )

        check_lines = sorted(
            node.lineno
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
            == "typing_common.check_files"
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id
            in {
                "CLINVAR_fnames",
                "commonvar_fnames",
            }
        )

        for index, extractor_line in enumerate(
            extractor_lines
        ):
            next_extractor = (
                extractor_lines[index + 1]
                if index + 1
                < len(extractor_lines)
                else float("inf")
            )

            communicate_after = [
                line
                for line in communicate_lines
                if extractor_line
                < line
                < next_extractor
            ]

            self.assertTrue(
                communicate_after
            )

            first_communicate = min(
                communicate_after
            )

            check_after = [
                line
                for line in check_lines
                if first_communicate
                < line
                < next_extractor
            ]

            self.assertTrue(
                check_after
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
