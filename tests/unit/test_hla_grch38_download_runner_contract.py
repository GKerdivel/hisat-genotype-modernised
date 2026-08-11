"""Contract for the HLA GRCh38 compound download migration."""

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


TARGET_URL = (
    "ftp://ftp.ccb.jhu.edu/pub/infphilo/"
    "hisat2/data/grch38.tar.gz"
)


EXPECTED = [
    (
        "wget",
        TARGET_URL,
    ),
    (
        "tar",
        "xvzf",
        "grch38.tar.gz",
    ),
    (
        "rm",
        "grch38.tar.gz",
    ),
]


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(
            node.value
        )

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


def literal_argv(call):
    if not (
        call.args
        and isinstance(
            call.args[0],
            ast.List,
        )
    ):
        return None

    values = []

    for element in call.args[0].elts:
        try:
            values.append(
                ast.literal_eval(
                    element
                )
            )
        except Exception:
            return None

    return tuple(values)


class HlaGrch38DownloadRunnerTests(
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

    def target_calls(self):
        found = []

        for node in ast.walk(
            self.tree
        ):
            if not (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "run_command"
            ):
                continue

            argv = literal_argv(node)

            if argv in EXPECTED:
                found.append(
                    (
                        node.lineno,
                        argv,
                        node,
                    )
                )

        found.sort(
            key=lambda item: item[0]
        )

        return found

    def test_three_commands_exist(
        self,
    ):
        self.assertEqual(
            [
                item[1]
                for item
                in self.target_calls()
            ],
            EXPECTED,
        )

    def test_order_is_preserved(
        self,
    ):
        calls = self.target_calls()

        self.assertEqual(
            len(calls),
            3,
        )

        self.assertLess(
            calls[0][0],
            calls[1][0],
        )

        self.assertLess(
            calls[1][0],
            calls[2][0],
        )

    def test_required_commands_fail_fast_and_cleanup_is_best_effort(
        self,
    ):
        observed = {}

        for _, _, call in (
            self.target_calls()
        ):
            keywords = {
                item.arg: item.value
                for item
                in call.keywords
            }

            self.assertIn(
                "check",
                keywords,
            )

            self.assertIsInstance(
                keywords["check"],
                ast.Constant,
            )

            command = ast.unparse(
                call.args[0]
            )

            expected = (
                command
                != "['rm', 'grch38.tar.gz']"
            )

            self.assertIs(
                keywords["check"].value,
                expected,
                command,
            )

            observed[command] = (
                keywords["check"].value
            )

        self.assertEqual(
            len(observed),
            3,
        )

        self.assertIs(
            observed[
                "['rm', 'grch38.tar.gz']"
            ],
            False,
        )

    def test_streams_remain_inherited(
        self,
    ):
        forbidden = {
            "stdin",
            "stdout",
            "stderr",
            "text",
        }

        for _, _, call in (
            self.target_calls()
        ):
            options = {
                item.arg
                for item
                in call.keywords
            }

            self.assertFalse(
                forbidden & options
            )

    def test_shell_option_is_absent(
        self,
    ):
        for _, _, call in (
            self.target_calls()
        ):
            options = {
                item.arg
                for item
                in call.keywords
            }

            self.assertNotIn(
                "shell",
                options,
            )

    def test_historical_compound_shell_is_absent(
        self,
    ):
        found = []

        for node in ast.walk(
            self.tree
        ):
            if not (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "os.system"
            ):
                continue

            rendered = ast.unparse(
                node
            )

            if (
                "grch38.tar.gz"
                in rendered
                and "tar xvzf"
                in rendered
                and "rm grch38.tar.gz"
                in rendered
            ):
                found.append(node)

        self.assertEqual(
            found,
            [],
        )

    def test_hla_cyp_has_no_os_system(
        self,
    ):
        calls = [
            node
            for node in ast.walk(
                self.tree
            )
            if (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "os.system"
            )
        ]

        self.assertEqual(
            calls,
            [],
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
