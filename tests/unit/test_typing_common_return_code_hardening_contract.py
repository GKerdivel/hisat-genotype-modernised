"""Contract for typing-common blocking command failure hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py"
)


TARGETS = {
    "download_genome_and_index": 7,
    "download_genotype_genome": 4,
    "clone_hisatgenotype_database": 1,
}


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


class TypingCommonReturnCodeHardeningTests(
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
                ast.FunctionDef,
            )
        }

    def runner_calls(self, name):
        return [
            node
            for node in ast.walk(
                self.functions[name]
            )
            if (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "run_command"
            )
        ]

    @staticmethod
    def check_value(call):
        values = [
            kw.value
            for kw in call.keywords
            if kw.arg == "check"
        ]

        if len(values) != 1:
            raise AssertionError(
                "Exactly one check= "
                "argument is required."
            )

        value = values[0]

        if not (
            isinstance(
                value,
                ast.Constant,
            )
            and isinstance(
                value.value,
                bool,
            )
        ):
            raise AssertionError(
                "check= must be an "
                "explicit boolean."
            )

        return value.value

    @staticmethod
    def command(call):
        return (
            ast.unparse(
                call.args[0]
            )
            if call.args
            else ""
        )

    @staticmethod
    def is_cleanup(call):
        if not call.args:
            return False

        argv = call.args[0]

        return (
            isinstance(argv, ast.List)
            and argv.elts
            and isinstance(
                argv.elts[0],
                ast.Constant,
            )
            and argv.elts[0].value
            == "rm"
        )

    def test_exact_target_call_counts(
        self,
    ):
        for name, expected in (
            TARGETS.items()
        ):
            self.assertEqual(
                len(
                    self.runner_calls(
                        name
                    )
                ),
                expected,
                name,
            )

        self.assertEqual(
            sum(
                len(
                    self.runner_calls(
                        name
                    )
                )
                for name in TARGETS
            ),
            12,
        )

    def test_exactly_ten_required_commands_fail_fast(
        self,
    ):
        calls = [
            call
            for name in TARGETS
            for call in self.runner_calls(
                name
            )
        ]

        strict = [
            call
            for call in calls
            if self.check_value(
                call
            ) is True
        ]

        self.assertEqual(
            len(strict),
            10,
        )

    def test_only_archive_cleanup_remains_unchecked(
        self,
    ):
        unchecked = []

        for name in TARGETS:
            for call in self.runner_calls(
                name
            ):
                if self.check_value(
                    call
                ) is False:
                    unchecked.append(
                        (
                            name,
                            self.command(call),
                        )
                    )

        self.assertEqual(
            unchecked,
            [
                (
                    "download_genome_and_index",
                    "['rm', 'grch38.tar.gz']",
                ),
                (
                    "download_genotype_genome",
                    (
                        "['rm', "
                        "'genotype_genome_20180128.tar.gz']"
                    ),
                ),
            ],
        )

    def test_cleanup_and_check_policy_match(
        self,
    ):
        for name in TARGETS:
            for call in self.runner_calls(
                name
            ):
                self.assertIs(
                    self.check_value(
                        call
                    ),
                    not self.is_cleanup(
                        call
                    ),
                    (
                        f"{name}:"
                        f"{call.lineno}: "
                        f"{self.command(call)}"
                    ),
                )

    def test_clone_is_fail_fast(
        self,
    ):
        calls = self.runner_calls(
            "clone_hisatgenotype_database"
        )

        self.assertEqual(
            len(calls),
            1,
        )

        self.assertTrue(
            self.check_value(
                calls[0]
            )
        )

        self.assertIn(
            "git",
            self.command(
                calls[0]
            ),
        )

        self.assertIn(
            "clone",
            self.command(
                calls[0]
            ),
        )

    def test_no_shell_option_added(
        self,
    ):
        for name in TARGETS:
            for call in self.runner_calls(
                name
            ):
                self.assertNotIn(
                    "shell",
                    {
                        kw.arg
                        for kw
                        in call.keywords
                    },
                )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
