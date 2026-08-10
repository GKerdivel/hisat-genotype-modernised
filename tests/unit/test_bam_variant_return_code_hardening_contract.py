"""Contract for BAM/index and variant prerequisite failure hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


TARGETS = {
    (
        "etc/hisatgenotype_hla_cyp.py",
        "HLA_typing",
    ): 1,

    (
        "hisatgenotype_modules/_legacy_cli.py",
        "index_bam",
    ): 1,

    (
        "hisatgenotype_modules/hisatgenotype_typing_core.py",
        "typing",
    ): 1,

    (
        "hisatgenotype_tools/hisatgenotype_legacy.py",
        "align_reads",
    ): 1,

    (
        "hisatgenotype_tools/hisatgenotype_legacy.py",
        "index_bam",
    ): 1,

    (
        "hisatgenotype_tools/hisatgenotype_call_variants.py",
        "samtools_caller",
    ): 2,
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


class BamVariantReturnCodeHardeningTests(
    unittest.TestCase
):
    def test_exactly_seven_target_calls_are_fail_fast(
        self,
    ):
        observed = []

        for (
            relative,
            function_name,
        ), expected_count in (
            TARGETS.items()
        ):
            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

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
                    relative,
                    function_name,
                ),
            )

            calls = [
                node
                for node in ast.walk(
                    functions[0]
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == "run_command"
                )
            ]

            self.assertEqual(
                len(calls),
                expected_count,
                (
                    relative,
                    function_name,
                ),
            )

            for call in calls:
                checks = [
                    kw.value
                    for kw
                    in call.keywords
                    if kw.arg == "check"
                ]

                self.assertEqual(
                    len(checks),
                    1,
                )

                self.assertIsInstance(
                    checks[0],
                    ast.Constant,
                )

                self.assertIs(
                    checks[0].value,
                    True,
                    (
                        relative,
                        function_name,
                        call.lineno,
                    ),
                )

                self.assertNotIn(
                    "shell",
                    {
                        kw.arg
                        for kw
                        in call.keywords
                    },
                )

                observed.append(
                    (
                        relative,
                        function_name,
                        call.lineno,
                    )
                )

        self.assertEqual(
            len(observed),
            7,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
