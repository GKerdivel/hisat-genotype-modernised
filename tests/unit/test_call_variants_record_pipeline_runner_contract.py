"""Contract for the final record_variants shell pipeline migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_call_variants.py"
)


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


class RecordVariantsPipelineRunnerTests(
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

        functions = [
            node
            for node in cls.tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == "record_variants"
            )
        ]

        if len(functions) != 1:
            raise RuntimeError(
                "record_variants introuvable "
                "ou ambiguë."
            )

        cls.function = functions[0]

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

    def test_repository_target_has_no_os_system(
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

    def test_aligner_command_remains_dynamic_cmd(
        self,
    ):
        call = self.assigned_spawn(
            "aligner_proc"
        ).value

        self.assertGreaterEqual(
            len(call.args),
            1,
        )

        self.assertIsInstance(
            call.args[0],
            ast.Name,
        )

        self.assertEqual(
            call.args[0].id,
            "cmd",
        )

    def test_aligner_stdout_is_pipe(
        self,
    ):
        call = self.assigned_spawn(
            "aligner_proc"
        ).value

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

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

    def test_samtools_command_is_exact(
        self,
    ):
        call = self.assigned_spawn(
            "samtools_proc"
        ).value

        argv = call.args[0]

        self.assertIsInstance(
            argv,
            ast.List,
        )

        self.assertEqual(
            [
                ast.literal_eval(
                    element
                )
                for element
                in argv.elts
            ],
            [
                "samtools",
                "view",
                "-Sb",
                "-",
            ],
        )

    def test_samtools_consumes_aligner_stdout(
        self,
    ):
        call = self.assigned_spawn(
            "samtools_proc"
        ).value

        keywords = {
            item.arg: item.value
            for item in call.keywords
        }

        self.assertEqual(
            ast.unparse(
                keywords["stdin"]
            ),
            "aligner_proc.stdout",
        )

        self.assertEqual(
            ast.unparse(
                keywords["stdout"]
            ),
            "bam_out",
        )

        self.assertNotIn(
            "shell",
            keywords,
        )

        self.assertNotIn(
            "text",
            keywords,
        )

    def test_bam_redirection_is_binary(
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
                    == "bam_fname"
                ):
                    continue

                matches.append(
                    (
                        item,
                        call,
                    )
                )

        self.assertEqual(
            len(matches),
            1,
        )

        item, call = matches[0]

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
            "bam_out",
        )

    def test_shell_tokens_are_removed_from_cmd(
        self,
    ):
        offending = []

        for node in ast.walk(
            self.function
        ):
            if not (
                isinstance(
                    node,
                    ast.AugAssign,
                )
                and isinstance(
                    node.target,
                    ast.Name,
                )
                and node.target.id
                == "cmd"
            ):
                continue

            rendered = ast.unparse(
                node.value
            )

            if (
                "'|'" in rendered
                or "'>'" in rendered
            ):
                offending.append(node)

        self.assertEqual(
            offending,
            [],
        )

    def test_pipeline_lifecycle_is_explicit(
        self,
    ):
        aligner_assign = (
            self.assigned_spawn(
                "aligner_proc"
            )
        )

        samtools_assign = (
            self.assigned_spawn(
                "samtools_proc"
            )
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

            if (
                name
                == "aligner_proc.stdout.close"
            ):
                close_calls.append(node)

            elif (
                name
                == "samtools_proc.communicate"
            ):
                communicate_calls.append(
                    node
                )

            elif (
                name
                == "aligner_proc.wait"
            ):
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
            aligner_assign.lineno,
            samtools_assign.lineno,
        )

        self.assertLess(
            samtools_assign.lineno,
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
            if not (
                isinstance(
                    node,
                    ast.Attribute,
                )
                and node.attr
                == "returncode"
            ):
                continue

            owner = ast.unparse(
                node.value
            )

            if owner in {
                "aligner_proc",
                "samtools_proc",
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
