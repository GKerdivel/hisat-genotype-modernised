"""Contracts for simple shell-to-argv migrations."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

FILES = (
    ROOT
    / "etc"
    / "hisatgenotype_hla_cyp.py",

    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py",
)


EXPECTED = {
    (
        "git",
        "clone",
        "https://github.com/jrob119/IMGTHLA.git",
    ),
    (
        "samtools",
        "faidx",
        "genome.fa",
    ),
    (
        "git",
        "clone",
        "https://github.com/DaehwanKimLab/"
        "hisatgenotype_db.git",
    ),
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


def argv_tuple(call):
    if not call.args:
        return None

    value = call.args[0]

    if not isinstance(
        value,
        ast.List,
    ):
        return None

    result = []

    for element in value.elts:
        if not (
            isinstance(
                element,
                ast.Constant,
            )
            and isinstance(
                element.value,
                str,
            )
        ):
            return None

        result.append(
            element.value
        )

    return tuple(result)


class SimpleShellArgvRunnerContractTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.trees = {
            path: ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )
            for path in FILES
        }

    def target_runner_calls(self):
        calls = []

        for path, tree in self.trees.items():
            for node in ast.walk(tree):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                if dotted_name(
                    node.func
                ) != "run_command":
                    continue

                command = argv_tuple(
                    node
                )

                if command in EXPECTED:
                    calls.append(
                        (
                            path,
                            node,
                            command,
                        )
                    )

        return calls

    def test_all_three_commands_use_runner(self):
        """The three commands migrated by the original phase remain explicit."""

        import ast
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]

        expected = [
            (
                "etc/hisatgenotype_hla_cyp.py",
                (
                    "git",
                    "clone",
                    "https://github.com/jrob119/IMGTHLA.git",
                ),
            ),
            (
                "etc/hisatgenotype_hla_cyp.py",
                (
                    "samtools",
                    "faidx",
                    "genome.fa",
                ),
            ),
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_common.py",
                (
                    "git",
                    "clone",
                    "https://github.com/"
                    "DaehwanKimLab/"
                    "hisatgenotype_db.git",
                ),
            ),
        ]

        found = []

        for relative, expected_argv in expected:
            source = root / relative

            tree = ast.parse(
                source.read_text(
                    encoding="utf-8",
                ),
                filename=str(source),
            )

            for node in ast.walk(tree):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                if isinstance(
                    node.func,
                    ast.Name,
                ):
                    name = node.func.id
                else:
                    name = ""

                if (
                    name != "run_command"
                    or not node.args
                    or not isinstance(
                        node.args[0],
                        ast.List,
                    )
                ):
                    continue

                argv = []

                for element in node.args[0].elts:
                    if not isinstance(
                        element,
                        ast.Constant,
                    ):
                        argv = None
                        break

                    argv.append(
                        element.value
                    )

                if (
                    argv is not None
                    and tuple(argv)
                    == expected_argv
                ):
                    found.append(
                        (
                            relative,
                            expected_argv,
                        )
                    )

        self.assertCountEqual(
            found,
            expected,
        )

    def test_check_policy_is_explicit(
        self,
    ):
        expected = {
            (
                "etc/hisatgenotype_hla_cyp.py",
                (
                    "git",
                    "clone",
                    "https://github.com/jrob119/IMGTHLA.git",
                ),
            ): False,
            (
                "etc/hisatgenotype_hla_cyp.py",
                (
                    "samtools",
                    "faidx",
                    "genome.fa",
                ),
            ): False,
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_common.py",
                (
                    "samtools",
                    "faidx",
                    "genome.fa",
                ),
            ): True,
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_common.py",
                (
                    "git",
                    "clone",
                    "https://github.com/"
                    "DaehwanKimLab/"
                    "hisatgenotype_db.git",
                ),
            ): True,
        }

        observed = {}

        for path, call, command in (
            self.target_runner_calls()
        ):
            checks = [
                keyword.value
                for keyword in call.keywords
                if keyword.arg == "check"
            ]

            self.assertEqual(
                len(checks),
                1,
                (path, command),
            )

            self.assertIsInstance(
                checks[0],
                ast.Constant,
            )

            relative = str(
                path.relative_to(ROOT)
            )

            key = (
                relative,
                command,
            )

            self.assertIn(
                key,
                expected,
                (
                    "Unexpected target call",
                    key,
                ),
            )

            observed[key] = (
                checks[0].value
            )

            self.assertIs(
                checks[0].value,
                expected[key],
                (
                    key,
                    "expected check=%s"
                    % expected[key],
                ),
            )

        self.assertEqual(
            observed,
            expected,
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

        for path, call, command in (
            self.target_runner_calls()
        ):
            names = {
                keyword.arg
                for keyword in call.keywords
            }

            self.assertFalse(
                names & forbidden,
                (path, command),
            )

    def test_no_shell_option_is_added(
        self,
    ):
        for path, call, command in (
            self.target_runner_calls()
        ):
            names = {
                keyword.arg
                for keyword in call.keywords
            }

            self.assertNotIn(
                "shell",
                names,
                (path, command),
            )

    def test_historical_os_system_calls_are_gone(
        self,
    ):
        bad_markers = (
            "IMGTHLA.git",
            "hisatgenotype_db.git",
            "samtools faidx genome.fa",
        )

        found = []

        for path, tree in self.trees.items():
            for node in ast.walk(tree):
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

                if any(
                    marker in rendered
                    for marker in bad_markers
                ):
                    found.append(
                        (
                            path,
                            node.lineno,
                            rendered,
                        )
                    )

        self.assertEqual(
            found,
            [],
        )

    def test_run_command_is_imported(
        self,
    ):
        for path, tree in self.trees.items():
            imports = [
                node
                for node in tree.body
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
                path,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
