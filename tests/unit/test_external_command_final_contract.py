"""Final external-command contract for phase 6.9C."""

from __future__ import annotations

from collections import Counter
import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

RUNTIME_DIRS = (
    "etc",
    "hisatgenotype_modules",
    "hisatgenotype_tools",
)

RUNNER = (
    ROOT
    / "hisatgenotype_modules"
    / "_command_runner.py"
)

DIRECT_EXECUTION_APIS = {
    "os.system",
    "os.popen",
    "subprocess.call",
    "subprocess.check_call",
    "subprocess.check_output",
    "subprocess.run",
    "subprocess.Popen",
}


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


def runtime_modules():
    for dirname in RUNTIME_DIRS:
        for path in sorted(
            (ROOT / dirname).rglob("*.py")
        ):
            text = path.read_text(
                encoding="utf-8",
            )

            tree = ast.parse(
                text,
                filename=str(path),
            )

            yield path, tree


def calls_named(
    tree,
    name,
):
    return [
        node
        for node in ast.walk(tree)
        if (
            isinstance(node, ast.Call)
            and dotted_name(
                node.func
            ) == name
        )
    ]


class ExternalCommandFinalContractTests(
    unittest.TestCase
):
    def test_exactly_71_spawn_command_sites_exist(
        self,
    ):
        count = 0

        for _path, tree in runtime_modules():
            count += len(
                calls_named(
                    tree,
                    "spawn_command",
                )
            )

        self.assertEqual(
            count,
            71,
        )


    def test_spawn_status_helpers_match_final_partition(
        self,
    ):
        process_checks = 0
        pipeline_checks = 0

        for _path, tree in runtime_modules():
            process_checks += len(
                calls_named(
                    tree,
                    "check_process_returncode",
                )
            )

            pipeline_checks += len(
                calls_named(
                    tree,
                    "check_pipeline_returncodes",
                )
            )

        # C1: 21 communicate
        # C2: 16 stdout drain
        # C4:  8 dynamic gzip finalizers
        self.assertEqual(
            process_checks,
            45,
        )

        # C3: 11 producer/consumer pipelines
        #     representing 22 spawn sites.
        self.assertEqual(
            pipeline_checks,
            11,
        )


    def test_exactly_32_run_command_sites_exist(
        self,
    ):
        modes = Counter()

        total = 0

        for path, tree in runtime_modules():
            if path == RUNNER:
                continue

            for call in calls_named(
                tree,
                "run_command",
            ):
                total += 1

                checks = [
                    keyword.value
                    for keyword
                    in call.keywords
                    if keyword.arg
                    == "check"
                ]

                self.assertEqual(
                    len(checks),
                    1,
                    (
                        path.relative_to(ROOT),
                        call.lineno,
                        "check must be explicit",
                    ),
                )

                check = checks[0]

                self.assertIsInstance(
                    check,
                    ast.Constant,
                    (
                        path.relative_to(ROOT),
                        call.lineno,
                    ),
                )

                self.assertIn(
                    check.value,
                    {
                        True,
                        False,
                    },
                )

                modes[
                    check.value
                ] += 1

        self.assertEqual(
            total,
            32,
        )

        self.assertEqual(
            modes[True],
            28,
        )

        self.assertEqual(
            modes[False],
            4,
        )


    def test_direct_execution_is_confined_to_runner(
        self,
    ):
        observed = []

        for path, tree in runtime_modules():
            for node in ast.walk(tree):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                api = dotted_name(
                    node.func
                )

                if api not in (
                    DIRECT_EXECUTION_APIS
                ):
                    continue

                observed.append(
                    (
                        path.relative_to(
                            ROOT
                        ).as_posix(),
                        node.lineno,
                        api,
                    )
                )

        expected = [
            (
                "hisatgenotype_modules/"
                "_command_runner.py",
                None,
                "subprocess.run",
            ),
            (
                "hisatgenotype_modules/"
                "_command_runner.py",
                None,
                "subprocess.Popen",
            ),
        ]

        self.assertEqual(
            len(observed),
            2,
            observed,
        )

        normalized = sorted(
            (
                filename,
                api,
            )
            for filename, _line, api
            in observed
        )

        expected_normalized = sorted(
            (
                filename,
                api,
            )
            for filename, _line, api
            in expected
        )

        self.assertEqual(
            normalized,
            expected_normalized,
        )


    def test_no_direct_shell_true_exists(
        self,
    ):
        violations = []

        for path, tree in runtime_modules():
            for node in ast.walk(tree):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                api = dotted_name(
                    node.func
                )

                if api not in {
                    "subprocess.run",
                    "subprocess.Popen",
                }:
                    continue

                for keyword in (
                    node.keywords
                ):
                    if (
                        keyword.arg
                        == "shell"
                        and isinstance(
                            keyword.value,
                            ast.Constant,
                        )
                        and keyword.value.value
                        is True
                    ):
                        violations.append(
                            (
                                path.relative_to(
                                    ROOT
                                ).as_posix(),
                                node.lineno,
                                api,
                            )
                        )

        self.assertEqual(
            violations,
            [],
        )


    def test_runner_has_exactly_one_of_each_helper(
        self,
    ):
        tree = ast.parse(
            RUNNER.read_text(
                encoding="utf-8",
            ),
            filename=str(RUNNER),
        )

        functions = Counter(
            node.name
            for node in tree.body
            if isinstance(
                node,
                ast.FunctionDef,
            )
        )

        self.assertEqual(
            functions[
                "run_command"
            ],
            1,
        )

        self.assertEqual(
            functions[
                "spawn_command"
            ],
            1,
        )

        self.assertEqual(
            functions[
                "check_process_returncode"
            ],
            1,
        )

        self.assertEqual(
            functions[
                "check_pipeline_returncodes"
            ],
            1,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
