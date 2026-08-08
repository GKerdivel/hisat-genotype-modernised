"""Contract for HISAT2 inspect redirection migration."""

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


class Hisat2InspectRedirectionTests(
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

    def target_runner_calls(self):
        calls = []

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

            if not node.args:
                continue

            argv = node.args[0]

            if not (
                isinstance(argv, ast.List)
                and len(argv.elts) == 2
            ):
                continue

            first, second = argv.elts

            if (
                isinstance(first, ast.Name)
                and first.id
                == "hisat2_inspect"
                and isinstance(
                    second,
                    ast.Constant,
                )
                and second.value
                == "grch38/genome"
            ):
                calls.append(node)

        return calls

    def test_runner_call_exists_once(
        self,
    ):
        self.assertEqual(
            len(
                self.target_runner_calls()
            ),
            1,
        )

    def test_stdout_is_redirected(
        self,
    ):
        call = (
            self.target_runner_calls()[0]
        )

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

        stdout = keywords[
            "stdout"
        ]

        self.assertIsInstance(
            stdout,
            ast.Name,
        )

        self.assertEqual(
            stdout.id,
            "genome_out",
        )

    def test_check_false_is_preserved(
        self,
    ):
        call = (
            self.target_runner_calls()[0]
        )

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

        check = keywords["check"]

        self.assertIsInstance(
            check,
            ast.Constant,
        )

        self.assertIs(
            check.value,
            False,
        )

    def test_no_unwanted_runner_options(
        self,
    ):
        call = (
            self.target_runner_calls()[0]
        )

        options = {
            item.arg
            for item in call.keywords
        }

        self.assertFalse(
            options
            & {
                "stdin",
                "stderr",
                "shell",
                "text",
            }
        )

    def test_output_file_uses_binary_write(
        self,
    ):
        matches = []

        for node in ast.walk(
            self.tree
        ):
            if not isinstance(
                node,
                ast.With,
            ):
                continue

            for item in node.items:
                call = (
                    item.context_expr
                )

                if not (
                    isinstance(
                        call,
                        ast.Call,
                    )
                    and dotted_name(
                        call.func
                    ) == "open"
                    and len(
                        call.args
                    ) >= 2
                ):
                    continue

                filename = call.args[0]
                mode = call.args[1]

                if (
                    isinstance(
                        filename,
                        ast.Constant,
                    )
                    and filename.value
                    == "genome.fa"
                    and isinstance(
                        mode,
                        ast.Constant,
                    )
                    and mode.value
                    == "wb"
                ):
                    matches.append(
                        item
                    )

        self.assertEqual(
            len(matches),
            1,
        )

    def test_old_shell_redirection_is_absent(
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

            rendered = ast.unparse(node)

            if (
                "grch38/genome"
                in rendered
                and "> genome.fa"
                in rendered
            ):
                found.append(node)

        self.assertEqual(
            found,
            [],
        )

    def test_grch38_preparation_precedes_inspect(self):
        """GRCh38 preparation still precedes hisat2-inspect."""

        expected = [
            (
                "wget",
                "ftp://ftp.ccb.jhu.edu/pub/infphilo/"
                "hisat2/data/grch38.tar.gz",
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

        preparation = []

        inspect_line = None

        for node in ast.walk(self.tree):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            if dotted_name(
                node.func
            ) != "run_command":
                continue

            if not (
                node.args
                and isinstance(
                    node.args[0],
                    ast.List,
                )
            ):
                continue

            values = []

            for element in node.args[0].elts:
                try:
                    values.append(
                        ast.literal_eval(
                            element
                        )
                    )
                except Exception:
                    values = None
                    break

            if values is not None:
                argv = tuple(values)

                if argv in expected:
                    preparation.append(
                        (
                            node.lineno,
                            argv,
                        )
                    )

            rendered = ast.unparse(
                node.args[0]
            )

            if (
                "hisat2_inspect"
                in rendered
                and "grch38/genome"
                in rendered
            ):
                inspect_line = node.lineno

        preparation.sort(
            key=lambda item: item[0]
        )

        self.assertEqual(
            [
                argv
                for _, argv
                in preparation
            ],
            expected,
        )

        self.assertIsNotNone(
            inspect_line,
        )

        self.assertLess(
            preparation[-1][0],
            inspect_line,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
