"""Contracts for phase 6.9C1B communicate return-code checks."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


TARGETS = {
    "etc/hisatgenotype_hla_cyp.py": {
        "align_reads": {
            "bamsort_proc": 1,
            "bamindex_proc": 1,
        },
    },

    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py"
    ): {
        "build_index_if_not_exists": {
            "proc": 3,
        },
        "align_reads": {
            "bamsort_proc": 1,
            "bamindex_proc": 1,
        },
    },

    (
        "hisatgenotype_tools/"
        "hisatgenotype_legacy.py"
    ): {
        "perform_genotyping": {
            "genotype_proc": 1,
        },
    },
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


def owner_of_method(
    call,
    method,
):
    if not (
        isinstance(call, ast.Call)
        and isinstance(
            call.func,
            ast.Attribute,
        )
        and call.func.attr == method
        and isinstance(
            call.func.value,
            ast.Name,
        )
    ):
        return None

    return call.func.value.id


class CommunicateReturnCodeContractTests(
    unittest.TestCase
):
    def test_target_processes_are_checked(
        self,
    ):
        total_communicate = 0
        total_checks = 0

        for relative, scopes in (
            TARGETS.items()
        ):
            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            imports = [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.ImportFrom,
                    )
                    and node.module
                    and node.module.endswith(
                        "_command_runner"
                    )
                    and any(
                        alias.name
                        == "check_process_returncode"
                        for alias in node.names
                    )
                )
            ]

            self.assertEqual(
                len(imports),
                1,
                relative,
            )


            for scope_name, variables in (
                scopes.items()
            ):
                functions = [
                    node
                    for node in tree.body
                    if (
                        isinstance(
                            node,
                            ast.FunctionDef,
                        )
                        and node.name
                        == scope_name
                    )
                ]

                self.assertEqual(
                    len(functions),
                    1,
                    (
                        relative,
                        scope_name,
                    ),
                )

                function = functions[0]


                for variable, expected in (
                    variables.items()
                ):
                    communicates = [
                        node
                        for node
                        in ast.walk(function)
                        if (
                            owner_of_method(
                                node,
                                "communicate",
                            )
                            == variable
                        )
                    ]

                    checks = [
                        node
                        for node
                        in ast.walk(function)
                        if (
                            isinstance(
                                node,
                                ast.Call,
                            )
                            and dotted_name(
                                node.func
                            )
                            == (
                                "check_process_returncode"
                            )
                            and len(
                                node.args
                            ) == 1
                            and isinstance(
                                node.args[0],
                                ast.Name,
                            )
                            and node.args[0].id
                            == variable
                        )
                    ]

                    self.assertEqual(
                        len(communicates),
                        expected,
                        (
                            relative,
                            scope_name,
                            variable,
                            "communicate",
                        ),
                    )

                    self.assertEqual(
                        len(checks),
                        expected,
                        (
                            relative,
                            scope_name,
                            variable,
                            "check",
                        ),
                    )

                    total_communicate += (
                        len(communicates)
                    )

                    total_checks += (
                        len(checks)
                    )


        self.assertEqual(
            total_communicate,
            8,
        )

        self.assertEqual(
            total_checks,
            8,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
