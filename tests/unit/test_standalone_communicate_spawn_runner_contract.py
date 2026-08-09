"""Contract for standalone communicate Popen migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TARGETS = {
    ROOT
    / "etc"
    / "hisatgenotype_HLA_genotyping_PGs.py":
        {
            "test_hla_cmd": {
                "count": 1,
                "text": False,
                "process": "proc",
            },
        },

    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_process.py":
        {
            "aligner_cmd": {
                "count": 2,
                "text": True,
                "process": "align_proc",
            },
        },

    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_extract_RBG.py":
        {
            "cmd_aligner": {
                "count": 1,
                "text": True,
                "process": "align_proc",
            },
            "cmd_extractGene": {
                "count": 1,
                "text": True,
                "process": "extract_proc",
            },
        },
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


def first_arg_name(call):
    if not call.args:
        return ""

    arg = call.args[0]

    if isinstance(arg, ast.Name):
        return arg.id

    return ""


class StandaloneCommunicateRunnerTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.trees = {}

        for path in TARGETS:
            cls.trees[path] = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

    def calls_for(
        self,
        path,
        command,
        api,
    ):
        return [
            node
            for node in ast.walk(
                self.trees[path]
            )
            if (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == api
                and first_arg_name(node)
                == command
            )
        ]

    def test_exact_five_commands_use_runner(
        self,
    ):
        """Exactly the five process sites migrated by phase 6.8D use the runner."""

        scoped_targets = [
            (
                "hisatgenotype_HLA_genotyping_PGs.py",
                "test_HLA_genotyping",
                "test_hla_cmd",
                1,
            ),
            (
                "hisatgenotype_typing_process.py",
                "extract_vars",
                "aligner_cmd",
                2,
            ),
            (
                "hisatgenotype_extract_RBG.py",
                "extract_RBC",
                "cmd_aligner",
                1,
            ),
            (
                "hisatgenotype_extract_RBG.py",
                "extract_RBC",
                "cmd_extractGene",
                1,
            ),
        ]

        total = 0

        for (
            filename,
            function_name,
            command,
            expected_count,
        ) in scoped_targets:

            path = next(
                path
                for path in TARGETS
                if path.name == filename
            )

            tree = self.trees[path]

            functions = [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.FunctionDef,
                    )
                    and node.name
                    == function_name
                )
            ]

            self.assertEqual(
                len(functions),
                1,
                (
                    f"{filename}:"
                    f"{function_name}"
                ),
            )

            function = functions[0]

            calls = [
                node
                for node in ast.walk(function)
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == "spawn_command"
                    and first_arg_name(
                        node
                    )
                    == command
                )
            ]

            self.assertEqual(
                len(calls),
                expected_count,
                (
                    f"{filename}:"
                    f"{function_name}:"
                    f"{command}"
                ),
            )

            total += len(calls)

        self.assertEqual(
            total,
            5,
        )

    def test_targeted_direct_popen_calls_are_gone(
        self,
    ):
        """Only the five Popen sites in this phase are required to be gone."""

        scoped_targets = {
            (
                "hisatgenotype_HLA_genotyping_PGs.py",
                "test_HLA_genotyping",
                "test_hla_cmd",
            ),
            (
                "hisatgenotype_typing_process.py",
                "extract_vars",
                "aligner_cmd",
            ),
            (
                "hisatgenotype_extract_RBG.py",
                "extract_RBC",
                "cmd_aligner",
            ),
            (
                "hisatgenotype_extract_RBG.py",
                "extract_RBC",
                "cmd_extractGene",
            ),
        }

        for (
            filename,
            function_name,
            command,
        ) in scoped_targets:
            path = next(
                path
                for path in TARGETS
                if path.name == filename
            )

            tree = self.trees[path]

            functions = [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.FunctionDef,
                    )
                    and node.name
                    == function_name
                )
            ]

            self.assertEqual(
                len(functions),
                1,
                (
                    f"{filename}:"
                    f"{function_name}"
                ),
            )

            function = functions[0]

            calls = [
                node
                for node in ast.walk(
                    function
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == "subprocess.Popen"
                    and first_arg_name(
                        node
                    )
                    == command
                )
            ]

            self.assertEqual(
                calls,
                [],
                (
                    f"{filename}:"
                    f"{function_name}:"
                    f"{command}"
                ),
            )

    def test_stdout_and_stderr_contract_is_preserved(
        self,
    ):
        for path, commands in (
            TARGETS.items()
        ):
            for command in commands:
                for call in self.calls_for(
                    path,
                    command,
                    "spawn_command",
                ):
                    keywords = {
                        item.arg:
                            item.value
                        for item
                        in call.keywords
                    }

                    self.assertEqual(
                        dotted_name(
                            keywords[
                                "stdout"
                            ]
                        ),
                        "subprocess.PIPE",
                    )

                    stderr = ast.unparse(
                        keywords["stderr"]
                    )

                    self.assertIn(
                        "open('/dev/null', 'w')",
                        stderr,
                    )

    def test_text_mode_is_preserved(
        self,
    ):
        for path, commands in (
            TARGETS.items()
        ):
            for command, spec in (
                commands.items()
            ):
                calls = self.calls_for(
                    path,
                    command,
                    "spawn_command",
                )

                for call in calls:
                    keywords = {
                        item.arg:
                            item.value
                        for item
                        in call.keywords
                    }

                    self.assertNotIn(
                        "universal_newlines",
                        keywords,
                    )

                    if spec["text"]:
                        self.assertIn(
                            "text",
                            keywords,
                        )

                        self.assertIs(
                            ast.literal_eval(
                                keywords["text"]
                            ),
                            True,
                        )
                    else:
                        self.assertNotIn(
                            "text",
                            keywords,
                        )

    def test_no_shell_option_is_added(
        self,
    ):
        for path, commands in (
            TARGETS.items()
        ):
            for command in commands:
                for call in self.calls_for(
                    path,
                    command,
                    "spawn_command",
                ):
                    self.assertNotIn(
                        "shell",
                        {
                            item.arg
                            for item
                            in call.keywords
                        },
                    )

    def test_stdout_iteration_is_preserved(
        self,
    ):
        expected = {
            (
                "hisatgenotype_HLA_genotyping_PGs.py",
                "proc",
            ): 1,

            (
                "hisatgenotype_typing_process.py",
                "align_proc",
            ): 2,

            (
                "hisatgenotype_extract_RBG.py",
                "align_proc",
            ): 1,

            (
                "hisatgenotype_extract_RBG.py",
                "extract_proc",
            ): 1,
        }

        for (
            filename,
            variable
        ), minimum in expected.items():

            path = next(
                path
                for path in TARGETS
                if path.name == filename
            )

            iterations = [
                node
                for node in ast.walk(
                    self.trees[path]
                )
                if (
                    isinstance(
                        node,
                        ast.For,
                    )
                    and isinstance(
                        node.iter,
                        ast.Attribute,
                    )
                    and node.iter.attr
                    == "stdout"
                    and isinstance(
                        node.iter.value,
                        ast.Name,
                    )
                    and node.iter.value.id
                    == variable
                )
            ]

            self.assertGreaterEqual(
                len(iterations),
                minimum,
            )

    def test_communicate_lifecycle_is_preserved(
        self,
    ):
        expected = {
            (
                "hisatgenotype_HLA_genotyping_PGs.py",
                "proc",
            ): 1,

            (
                "hisatgenotype_typing_process.py",
                "align_proc",
            ): 2,

            (
                "hisatgenotype_extract_RBG.py",
                "align_proc",
            ): 1,

            (
                "hisatgenotype_extract_RBG.py",
                "extract_proc",
            ): 1,
        }

        for (
            filename,
            variable
        ), minimum in expected.items():

            path = next(
                path
                for path in TARGETS
                if path.name == filename
            )

            calls = [
                node
                for node in ast.walk(
                    self.trees[path]
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == (
                        variable
                        + ".communicate"
                    )
                )
            ]

            self.assertGreaterEqual(
                len(calls),
                minimum,
            )

    def test_return_codes_remain_unchecked(
        self,
    ):
        process_names = {
            spec["process"]
            for commands in TARGETS.values()
            for spec in commands.values()
        }

        for path, tree in (
            self.trees.items()
        ):
            reads = [
                node
                for node in ast.walk(tree)
                if (
                    isinstance(
                        node,
                        ast.Attribute,
                    )
                    and node.attr
                    == "returncode"
                    and isinstance(
                        node.value,
                        ast.Name,
                    )
                    and node.value.id
                    in process_names
                )
            ]

            self.assertEqual(
                reads,
                [],
                path.name,
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
