"""Contract for the build-genome commonvar pipeline migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_build_genome.py"
)


EXPECTED_AWK = (
    'BEGIN{OFS="\t"} '
    '{if($2 ~ /^chr/) {$2 = substr($2, 4)}; '
    'if($2 == "M") {$2 = "MT"} print}'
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


class BuildGenomeCommonvarPipelineTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.text = SOURCE.read_text(
            encoding="utf-8",
        )

        cls.tree = ast.parse(
            cls.text,
            filename=str(SOURCE),
        )

        cls.function = next(
            node
            for node in cls.tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == "build_genotype_genome"
            )
        )

    def assigned_spawn(self, name):
        matches = []

        for node in ast.walk(
            self.function
        ):
            if not (
                isinstance(
                    node,
                    ast.Assign,
                )
                and len(
                    node.targets
                ) == 1
                and isinstance(
                    node.targets[0],
                    ast.Name,
                )
                and node.targets[0].id
                == name
                and isinstance(
                    node.value,
                    ast.Call,
                )
                and dotted_name(
                    node.value.func
                ) == "spawn_command"
            ):
                continue

            matches.append(node)

        self.assertEqual(
            len(matches),
            1,
        )

        return matches[0]

    def test_build_genome_has_no_os_system(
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

    def test_gzip_command_is_preserved(
        self,
    ):
        assignment = self.assigned_spawn(
            "gzip_proc"
        )

        call = assignment.value

        argv = call.args[0]

        self.assertIsInstance(
            argv,
            ast.List,
        )

        self.assertEqual(
            len(argv.elts),
            3,
        )

        self.assertEqual(
            ast.literal_eval(
                argv.elts[0]
            ),
            "gzip",
        )

        self.assertEqual(
            ast.literal_eval(
                argv.elts[1]
            ),
            "-cd",
        )

        self.assertIsInstance(
            argv.elts[2],
            ast.Name,
        )

        self.assertEqual(
            argv.elts[2].id,
            "commonvar_gz",
        )

    def test_gzip_stdout_is_pipe(
        self,
    ):
        call = self.assigned_spawn(
            "gzip_proc"
        ).value

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

        self.assertIn(
            "stdout",
            keywords,
        )

        self.assertEqual(
            dotted_name(
                keywords["stdout"]
            ),
            "subprocess.PIPE",
        )

        self.assertNotIn(
            "shell",
            keywords,
        )

        self.assertNotIn(
            "text",
            keywords,
        )

    def test_awk_program_is_exact(
        self,
    ):
        assignments = [
            node
            for node in ast.walk(
                self.function
            )
            if (
                isinstance(
                    node,
                    ast.Assign,
                )
                and len(
                    node.targets
                ) == 1
                and isinstance(
                    node.targets[0],
                    ast.Name,
                )
                and node.targets[0].id
                == "awk_program"
            )
        ]

        self.assertEqual(
            len(assignments),
            1,
        )

        value = ast.literal_eval(
            assignments[0].value
        )

        self.assertEqual(
            value,
            EXPECTED_AWK,
        )

    def test_awk_consumes_gzip_stdout(
        self,
    ):
        call = self.assigned_spawn(
            "awk_proc"
        ).value

        argv = call.args[0]

        self.assertIsInstance(
            argv,
            ast.List,
        )

        self.assertEqual(
            ast.literal_eval(
                argv.elts[0]
            ),
            "awk",
        )

        self.assertIsInstance(
            argv.elts[1],
            ast.Name,
        )

        self.assertEqual(
            argv.elts[1].id,
            "awk_program",
        )

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

        self.assertEqual(
            ast.unparse(
                keywords["stdin"]
            ),
            "gzip_proc.stdout",
        )

        self.assertEqual(
            ast.unparse(
                keywords["stdout"]
            ),
            "commonvar_out",
        )

        self.assertNotIn(
            "shell",
            keywords,
        )

        self.assertNotIn(
            "text",
            keywords,
        )

    def test_output_redirection_is_binary(
        self,
    ):
        matches = []

        for node in ast.walk(
            self.function
        ):
            if not isinstance(
                node,
                ast.With,
            ):
                continue

            for item in node.items:
                call = item.context_expr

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

                if not (
                    isinstance(
                        call.args[0],
                        ast.Name,
                    )
                    and call.args[0].id
                    == "commonvar_txt"
                ):
                    continue

                matches.append(
                    (
                        node,
                        item,
                        call,
                    )
                )

        self.assertEqual(
            len(matches),
            1,
        )

        _, item, call = matches[0]

        self.assertEqual(
            ast.literal_eval(
                call.args[1]
            ),
            "wb",
        )

        self.assertIsInstance(
            item.optional_vars,
            ast.Name,
        )

        self.assertEqual(
            item.optional_vars.id,
            "commonvar_out",
        )

    def test_pipeline_lifecycle_is_explicit(
        self,
    ):
        gzip_assign = self.assigned_spawn(
            "gzip_proc"
        )

        awk_assign = self.assigned_spawn(
            "awk_proc"
        )

        close_calls = []
        communicate_calls = []
        wait_calls = []

        for node in ast.walk(
            self.function
        ):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            name = dotted_name(
                node.func
            )

            if name == "gzip_proc.stdout.close":
                close_calls.append(node)

            elif name == "awk_proc.communicate":
                communicate_calls.append(node)

            elif name == "gzip_proc.wait":
                wait_calls.append(node)

        self.assertEqual(
            len(close_calls),
            1,
        )

        self.assertEqual(
            len(communicate_calls),
            1,
        )

        self.assertEqual(
            len(wait_calls),
            1,
        )

        self.assertLess(
            gzip_assign.lineno,
            awk_assign.lineno,
        )

        self.assertLess(
            awk_assign.lineno,
            close_calls[0].lineno,
        )

        self.assertLess(
            close_calls[0].lineno,
            communicate_calls[0].lineno,
        )

        self.assertLess(
            communicate_calls[0].lineno,
            wait_calls[0].lineno,
        )

    def test_return_codes_remain_unchecked(
        self,
    ):
        observed = []

        for node in ast.walk(
            self.function
        ):
            if not isinstance(
                node,
                ast.Attribute,
            ):
                continue

            if node.attr != "returncode":
                continue

            rendered = ast.unparse(
                node.value
            )

            if rendered in {
                "gzip_proc",
                "awk_proc",
            }:
                observed.append(node)

        self.assertEqual(
            observed,
            [],
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
