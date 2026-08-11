"""Final global run_command policy contract for phase 6.9B2C."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

RUNTIME_DIRS = (
    "etc",
    "hisatgenotype_modules",
    "hisatgenotype_tools",
)


EXPECTED_FALSE = {
    (
        "etc/hisatgenotype_hla_cyp.py",
        "genotyping",
        "['rm', 'grch38.tar.gz']",
    ),
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py",
        "download_genome_and_index",
        "['rm', 'grch38.tar.gz']",
    ),
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py",
        "download_genotype_genome",
        "['rm', 'genotype_genome_20180128.tar.gz']",
    ),
    (
        "hisatgenotype_modules/toolkit_cli.py",
        "main",
        "command",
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


def function_for_call(
    tree,
    call,
):
    candidates = []

    for node in ast.walk(tree):
        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        if not hasattr(
            node,
            "end_lineno",
        ):
            continue

        if (
            node.lineno
            <= call.lineno
            <= node.end_lineno
        ):
            candidates.append(node)

    if not candidates:
        return "<module>"

    candidates.sort(
        key=lambda node: (
            node.end_lineno
            - node.lineno
        )
    )

    return candidates[0].name


def check_policy(call):
    checks = [
        keyword.value
        for keyword in call.keywords
        if keyword.arg == "check"
    ]

    if not checks:
        return "DEFAULT"

    if len(checks) != 1:
        return "DYNAMIC"

    value = checks[0]

    if (
        isinstance(
            value,
            ast.Constant,
        )
        and value.value is True
    ):
        return "TRUE"

    if (
        isinstance(
            value,
            ast.Constant,
        )
        and value.value is False
    ):
        return "FALSE"

    return "DYNAMIC"


def runtime_calls():
    rows = []

    for directory in RUNTIME_DIRS:
        for path in sorted(
            (ROOT / directory).rglob(
                "*.py"
            )
        ):
            relative = path.relative_to(
                ROOT
            ).as_posix()

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            for call in ast.walk(tree):
                if not (
                    isinstance(
                        call,
                        ast.Call,
                    )
                    and dotted_name(
                        call.func
                    ) == "run_command"
                ):
                    continue

                command = (
                    ast.unparse(
                        call.args[0]
                    )
                    if call.args
                    else ""
                )

                rows.append(
                    (
                        relative,
                        function_for_call(
                            tree,
                            call,
                        ),
                        call.lineno,
                        command,
                        check_policy(call),
                        call,
                        tree,
                    )
                )

    return rows


class FinalRunCommandPolicyContractTests(
    unittest.TestCase
):
    def test_exactly_32_runtime_calls_exist(
        self,
    ):
        self.assertEqual(
            len(runtime_calls()),
            32,
        )

    def test_final_distribution_is_28_true_4_false(
        self,
    ):
        rows = runtime_calls()

        policies = [
            row[4]
            for row in rows
        ]

        self.assertEqual(
            policies.count("TRUE"),
            28,
        )

        self.assertEqual(
            policies.count("FALSE"),
            4,
        )

        self.assertEqual(
            policies.count("DEFAULT"),
            0,
        )

        self.assertEqual(
            policies.count("DYNAMIC"),
            0,
        )

    def test_only_expected_four_calls_are_false(
        self,
    ):
        observed = {
            (
                relative,
                scope,
                command,
            )
            for (
                relative,
                scope,
                _line,
                command,
                policy,
                _call,
                _tree,
            ) in runtime_calls()
            if policy == "FALSE"
        }

        self.assertEqual(
            observed,
            EXPECTED_FALSE,
        )

    def test_all_other_calls_are_fail_fast(
        self,
    ):
        for (
            relative,
            scope,
            line,
            command,
            policy,
            _call,
            _tree,
        ) in runtime_calls():

            identity = (
                relative,
                scope,
                command,
            )

            if identity in EXPECTED_FALSE:
                continue

            self.assertEqual(
                policy,
                "TRUE",
                (
                    relative,
                    scope,
                    line,
                    command,
                ),
            )

    def test_no_call_uses_shell_keyword(
        self,
    ):
        for (
            relative,
            scope,
            line,
            command,
            _policy,
            call,
            _tree,
        ) in runtime_calls():

            keywords = {
                keyword.arg
                for keyword
                in call.keywords
            }

            self.assertNotIn(
                "shell",
                keywords,
                (
                    relative,
                    scope,
                    line,
                    command,
                ),
            )

    def test_cleanup_exceptions_are_discarded(
        self,
    ):
        cleanup_targets = (
            EXPECTED_FALSE
            - {
                (
                    "hisatgenotype_modules/"
                    "toolkit_cli.py",
                    "main",
                    "command",
                ),
            }
        )

        for (
            relative,
            scope,
            line,
            command,
            policy,
            call,
            tree,
        ) in runtime_calls():

            identity = (
                relative,
                scope,
                command,
            )

            if identity not in cleanup_targets:
                continue

            parents = {}

            for parent in ast.walk(tree):
                for child in (
                    ast.iter_child_nodes(
                        parent
                    )
                ):
                    parents[child] = parent

            self.assertIsInstance(
                parents[call],
                ast.Expr,
                (
                    relative,
                    scope,
                    line,
                ),
            )

            self.assertEqual(
                policy,
                "FALSE",
            )

    def test_toolkit_false_status_is_propagated(
        self,
    ):
        path = (
            ROOT
            / "hisatgenotype_modules"
            / "toolkit_cli.py"
        )

        tree = ast.parse(
            path.read_text(
                encoding="utf-8",
            ),
            filename=str(path),
        )

        main = next(
            node
            for node in tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == "main"
            )
        )

        target_calls = [
            call
            for call in ast.walk(main)
            if (
                isinstance(
                    call,
                    ast.Call,
                )
                and dotted_name(
                    call.func
                ) == "run_command"
            )
        ]

        self.assertEqual(
            len(target_calls),
            1,
        )

        call = target_calls[0]

        self.assertEqual(
            check_policy(call),
            "FALSE",
        )

        parents = {}

        for parent in ast.walk(main):
            for child in ast.iter_child_nodes(
                parent
            ):
                parents[child] = parent

        # Runtime structure:
        #
        # code = run_command(
        #     command,
        #     check=False,
        # ).returncode
        #
        # Therefore the direct parent of the
        # run_command call is the .returncode
        # Attribute, not the Assign node.
        returncode_attr = parents.get(
            call
        )

        self.assertIsInstance(
            returncode_attr,
            ast.Attribute,
        )

        self.assertEqual(
            returncode_attr.attr,
            "returncode",
        )

        self.assertIs(
            returncode_attr.value,
            call,
        )

        assignment = parents.get(
            returncode_attr
        )

        self.assertIsInstance(
            assignment,
            ast.Assign,
        )

        self.assertEqual(
            len(assignment.targets),
            1,
        )

        self.assertIsInstance(
            assignment.targets[0],
            ast.Name,
        )

        variable = (
            assignment.targets[0].id
        )

        self.assertEqual(
            variable,
            "code",
        )

        status_is_inspected = False
        status_is_returned = False

        for node in ast.walk(main):
            if isinstance(
                node,
                ast.Compare,
            ):
                names = [
                    item
                    for item in ast.walk(node)
                    if (
                        isinstance(
                            item,
                            ast.Name,
                        )
                        and item.id
                        == variable
                    )
                ]

                if names:
                    status_is_inspected = True

            if (
                isinstance(
                    node,
                    ast.Return,
                )
                and isinstance(
                    node.value,
                    ast.Name,
                )
                and node.value.id
                == variable
            ):
                status_is_returned = True

        self.assertTrue(
            status_is_inspected,
            "toolkit_cli.main must inspect "
            "the command return code",
        )

        self.assertTrue(
            status_is_returned,
            "toolkit_cli.main must return "
            "the command return code",
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
