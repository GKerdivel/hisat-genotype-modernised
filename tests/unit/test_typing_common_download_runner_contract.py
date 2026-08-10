"""Contract for typing-common download shell migration."""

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


class TypingCommonDownloadContractTests(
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

    def function(self, name):
        return self.functions[name]

    def runner_calls(self, name):
        return [
            node
            for node in ast.walk(
                self.function(name)
            )
            if (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "run_command"
            )
        ]

    def test_target_functions_have_no_os_system(
        self,
    ):
        for name in (
            "download_genome_and_index",
            "download_genotype_genome",
        ):
            calls = [
                node
                for node in ast.walk(
                    self.function(name)
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    ) == "os.system"
                )
            ]

            self.assertEqual(
                calls,
                [],
            )

    def test_command_counts(
        self,
    ):
        self.assertEqual(
            len(
                self.runner_calls(
                    "download_genome_and_index"
                )
            ),
            7,
        )

        self.assertEqual(
            len(
                self.runner_calls(
                    "download_genotype_genome"
                )
            ),
            4,
        )

    def test_required_commands_fail_fast_and_cleanup_remains_best_effort(
        self,
    ):
        for name in (
            "download_genome_and_index",
            "download_genotype_genome",
        ):
            for call in self.runner_calls(
                name
            ):
                keywords = {
                    item.arg: item.value
                    for item in call.keywords
                }

                self.assertIn(
                    "check",
                    keywords,
                )

                self.assertIsInstance(
                    keywords["check"],
                    ast.Constant,
                )

                argv = (
                    call.args[0]
                    if call.args
                    else None
                )

                is_cleanup = (
                    isinstance(
                        argv,
                        ast.List,
                    )
                    and argv.elts
                    and isinstance(
                        argv.elts[0],
                        ast.Constant,
                    )
                    and argv.elts[0].value
                    == "rm"
                )

                self.assertIs(
                    keywords["check"].value,
                    not is_cleanup,
                    (
                        f"{name}:"
                        f"{call.lineno}: "
                        f"{ast.unparse(argv)}"
                    ),
                )

    def test_no_shell_option(
        self,
    ):
        for name in (
            "download_genome_and_index",
            "download_genotype_genome",
        ):
            for call in self.runner_calls(
                name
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

    def test_genome_fasta_redirection(
        self,
    ):
        function = self.function(
            "download_genome_and_index"
        )

        output_contexts = []

        for node in ast.walk(function):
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
                    and len(call.args) >= 2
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
                    and mode.value == "wb"
                ):
                    output_contexts.append(
                        item
                    )

        self.assertEqual(
            len(output_contexts),
            1,
        )

        inspect_calls = []

        for call in self.runner_calls(
            "download_genome_and_index"
        ):
            if not (
                call.args
                and isinstance(
                    call.args[0],
                    ast.List,
                )
            ):
                continue

            rendered = ast.unparse(
                call.args[0]
            )

            if (
                "hisat2-inspect"
                in rendered
                and "grch38/genome"
                in rendered
            ):
                inspect_calls.append(
                    call
                )

        self.assertEqual(
            len(inspect_calls),
            1,
        )

        keywords = {
            item.arg: item.value
            for item
            in inspect_calls[0].keywords
        }

        stdout = keywords["stdout"]

        self.assertIsInstance(
            stdout,
            ast.Name,
        )

        self.assertEqual(
            stdout.id,
            "genome_out",
        )

    def test_explicit_genotype_glob(
        self,
    ):
        function = self.function(
            "download_genotype_genome"
        )

        glob_calls = [
            node
            for node in ast.walk(function)
            if (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "glob.glob"
                and node.args
                and isinstance(
                    node.args[0],
                    ast.Constant,
                )
                and node.args[0].value
                == "genotype_genome*"
            )
        ]

        self.assertEqual(
            len(glob_calls),
            1,
        )

        source = ast.unparse(function)

        self.assertIn(
            "sorted(glob.glob("
            "'genotype_genome*'))",
            source,
        )

        self.assertIn(
            "genotype_genome_matches = "
            "['genotype_genome*']",
            source,
        )

    def test_glob_module_imported(
        self,
    ):
        imports = [
            alias.name
            for node in self.tree.body
            if isinstance(
                node,
                ast.Import,
            )
            for alias in node.names
        ]

        self.assertIn(
            "glob",
            imports,
        )

    def test_typing_common_has_no_os_system(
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
