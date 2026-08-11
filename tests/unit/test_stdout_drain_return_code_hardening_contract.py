"""Final contracts for phase 6.9C2 stdout-drain hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


EXPECTED = {
    "etc/extract_Omixon_HLA.py": 1,
    "etc/hisatgenotype_hla_cyp.py": 1,
    "etc/integraton_test.py": 2,
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py"
    ): 1,
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_core.py"
    ): 2,
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_process.py"
    ): 3,
    (
        "hisatgenotype_tools/"
        "hisatgenotype_convert_codis.py"
    ): 3,
    (
        "hisatgenotype_tools/"
        "hisatgenotype_extract_codis_data.py"
    ): 1,
    (
        "hisatgenotype_tools/"
        "hisatgenotype_extract_cyp_data.py"
    ): 1,
    (
        "hisatgenotype_tools/"
        "hisatgenotype_locus_samples.py"
    ): 1,
}


def wait_owner(statement):
    if not (
        isinstance(statement, ast.Expr)
        and isinstance(
            statement.value,
            ast.Call,
        )
        and isinstance(
            statement.value.func,
            ast.Attribute,
        )
        and statement.value.func.attr
        == "wait"
        and isinstance(
            statement.value.func.value,
            ast.Name,
        )
    ):
        return None

    return (
        statement.value.func.value.id
    )


def check_owner(statement):
    if not (
        isinstance(statement, ast.Expr)
        and isinstance(
            statement.value,
            ast.Call,
        )
        and isinstance(
            statement.value.func,
            ast.Name,
        )
        and statement.value.func.id
        == "check_process_returncode"
        and len(
            statement.value.args
        ) == 1
        and isinstance(
            statement.value.args[0],
            ast.Name,
        )
    ):
        return None

    return statement.value.args[0].id


def stdout_loop_owner(statement):
    if not isinstance(
        statement,
        ast.For,
    ):
        return None

    value = statement.iter

    if not (
        isinstance(value, ast.Attribute)
        and value.attr == "stdout"
        and isinstance(
            value.value,
            ast.Name,
        )
    ):
        return None

    return value.value.id


class StdoutDrainReturnCodeContractTests(
    unittest.TestCase
):
    def test_exactly_16_stdout_drains_are_completed_and_checked(
        self,
    ):
        observed_by_file = {}

        for relative in EXPECTED:
            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            observed = []

            for parent in ast.walk(tree):
                for _field, value in (
                    ast.iter_fields(parent)
                ):
                    if not isinstance(
                        value,
                        list,
                    ):
                        continue

                    for index in range(
                        len(value) - 2
                    ):
                        loop = value[index]
                        wait = value[
                            index + 1
                        ]
                        check = value[
                            index + 2
                        ]

                        loop_proc = (
                            stdout_loop_owner(
                                loop
                            )
                        )

                        if loop_proc is None:
                            continue

                        if (
                            wait_owner(wait)
                            != loop_proc
                        ):
                            continue

                        if (
                            check_owner(check)
                            != loop_proc
                        ):
                            continue

                        observed.append(
                            (
                                loop.lineno,
                                loop_proc,
                            )
                        )

            observed_by_file[
                relative
            ] = observed

            self.assertEqual(
                len(observed),
                EXPECTED[relative],
                (
                    relative,
                    observed,
                ),
            )

        total = sum(
            len(items)
            for items
            in observed_by_file.values()
        )

        self.assertEqual(
            total,
            16,
            observed_by_file,
        )


    def test_target_files_import_check_helper(
        self,
    ):
        for relative in EXPECTED:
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


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
