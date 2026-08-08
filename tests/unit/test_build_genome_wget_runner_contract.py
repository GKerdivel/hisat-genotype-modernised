"""Contracts for build-genome wget runner migration."""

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

CLINVAR_URL = (
    "ftp://ftp.ncbi.nlm.nih.gov/pub/clinvar/"
    "vcf_GRCh38/archive/2017/"
    "clinvar_20170404.vcf.gz"
)

COMMONVAR_FORMAT = (
    "http://hgdownload.cse.ucsc.edu/"
    "goldenPath/hg38/database/%s.txt.gz"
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


class BuildGenomeWgetRunnerTests(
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
        result = []

        for node in ast.walk(
            self.tree
        ):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            if dotted_name(
                node.func
            ) != "run_command":
                continue

            if not node.args:
                continue

            argv = node.args[0]

            if not (
                isinstance(argv, ast.List)
                and len(argv.elts) == 2
            ):
                continue

            first = argv.elts[0]

            if not (
                isinstance(
                    first,
                    ast.Constant,
                )
                and first.value == "wget"
            ):
                continue

            second = argv.elts[1]

            if (
                isinstance(
                    second,
                    ast.Constant,
                )
                and second.value
                == CLINVAR_URL
            ):
                result.append(
                    (
                        "clinvar",
                        node,
                    )
                )

            elif (
                isinstance(
                    second,
                    ast.BinOp,
                )
                and isinstance(
                    second.op,
                    ast.Mod,
                )
                and isinstance(
                    second.left,
                    ast.Constant,
                )
                and second.left.value
                == COMMONVAR_FORMAT
                and isinstance(
                    second.right,
                    ast.Name,
                )
                and second.right.id
                == "commonvar_fbase"
            ):
                result.append(
                    (
                        "commonvar",
                        node,
                    )
                )

        return result

    def test_two_wget_commands_use_runner(
        self,
    ):
        calls = (
            self.target_runner_calls()
        )

        self.assertEqual(
            len(calls),
            2,
        )

        self.assertEqual(
            {
                name
                for name, _ in calls
            },
            {
                "clinvar",
                "commonvar",
            },
        )

    def test_check_false_is_preserved(
        self,
    ):
        for name, call in (
            self.target_runner_calls()
        ):
            checks = [
                keyword.value
                for keyword
                in call.keywords
                if keyword.arg == "check"
            ]

            self.assertEqual(
                len(checks),
                1,
                name,
            )

            self.assertIsInstance(
                checks[0],
                ast.Constant,
            )

            self.assertIs(
                checks[0].value,
                False,
                name,
            )

    def test_streams_remain_inherited(
        self,
    ):
        forbidden = {
            "stdin",
            "stdout",
            "stderr",
            "text",
            "shell",
        }

        for name, call in (
            self.target_runner_calls()
        ):
            options = {
                keyword.arg
                for keyword
                in call.keywords
            }

            self.assertFalse(
                options & forbidden,
                name,
            )

    def test_no_target_wget_os_system_remains(
        self,
    ):
        found = []

        for node in ast.walk(
            self.tree
        ):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            if dotted_name(
                node.func
            ) != "os.system":
                continue

            rendered = ast.unparse(
                node
            )

            if (
                "clinvar_20170404.vcf.gz"
                in rendered
                or "database/%s.txt.gz"
                in rendered
            ):
                found.append(
                    (
                        node.lineno,
                        rendered,
                    )
                )

        self.assertEqual(
            found,
            [],
        )

    def test_complex_gzip_awk_pipeline_is_migrated(self):
        """The formerly deferred gzip/awk pipeline now uses explicit processes."""

        from pathlib import Path
        import ast

        source = (
            Path(__file__).resolve().parents[2]
            / "hisatgenotype_tools"
            / "hisatgenotype_build_genome.py"
        )

        tree = ast.parse(
            source.read_text(
                encoding="utf-8",
            ),
            filename=str(source),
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

        shell_pipeline = []

        gzip_spawn = []
        awk_spawn = []

        for node in ast.walk(tree):
            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            name = dotted_name(
                node.func
            )

            if name == "os.system":
                rendered = ast.unparse(
                    node
                )

                if (
                    "gzip -cd" in rendered
                    and "awk" in rendered
                ):
                    shell_pipeline.append(
                        node
                    )

            if name != "spawn_command":
                continue

            if not (
                node.args
                and isinstance(
                    node.args[0],
                    ast.List,
                )
                and node.args[0].elts
            ):
                continue

            first = node.args[0].elts[0]

            if not (
                isinstance(
                    first,
                    ast.Constant,
                )
                and isinstance(
                    first.value,
                    str,
                )
            ):
                continue

            if first.value == "gzip":
                gzip_spawn.append(
                    node
                )

            elif first.value == "awk":
                awk_spawn.append(
                    node
                )

        self.assertEqual(
            shell_pipeline,
            [],
        )

        self.assertEqual(
            len(gzip_spawn),
            1,
        )

        self.assertEqual(
            len(awk_spawn),
            1,
        )

    def test_run_command_is_imported(
        self,
    ):
        imports = [
            node
            for node in self.tree.body
            if isinstance(
                node,
                ast.ImportFrom,
            )
            and node.module
            == (
                "hisatgenotype_modules."
                "_command_runner"
            )
            and any(
                alias.name
                == "run_command"
                for alias in node.names
            )
        ]

        self.assertTrue(
            imports,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
