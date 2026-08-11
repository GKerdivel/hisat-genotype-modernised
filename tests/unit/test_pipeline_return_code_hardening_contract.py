"""Contracts for phase 6.9C3A pipeline hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


TARGETS = [
    (
        "etc/hisatgenotype_hla_cyp.py",
        "align_reads",
        "align_proc",
        "sambam_proc",
    ),
    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py",
        "align_reads",
        "align_proc",
        "sambam_proc",
    ),
    (
        "hisatgenotype_tools/"
        "hisatgenotype_build_genome.py",
        "build_genotype_genome",
        "gzip_proc",
        "awk_proc",
    ),
    (
        "hisatgenotype_tools/"
        "hisatgenotype_call_variants.py",
        "samtools_caller",
        "bcf_in",
        "bcf_out",
    ),
    (
        "hisatgenotype_tools/"
        "hisatgenotype_call_variants.py",
        "record_variants",
        "aligner_proc",
        "samtools_proc",
    ),
    (
        "hisatgenotype_tools/"
        "hisatgenotype_legacy.py",
        "align_reads",
        "align_proc",
        "sambam_proc",
    ),
]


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


def find_function(
    tree,
    name,
):
    matches = [
        node
        for node in tree.body
        if (
            isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name == name
        )
    ]

    if len(matches) != 1:
        raise AssertionError(
            (
                name,
                len(matches),
            )
        )

    return matches[0]


def calls_named(
    function,
    name,
):
    return [
        node
        for node in ast.walk(
            function
        )
        if (
            isinstance(node, ast.Call)
            and dotted_name(
                node.func
            ) == name
        )
    ]


class PipelineReturnCodeContractTests(
    unittest.TestCase
):
    def test_six_pipeline_pairs_are_fully_completed_and_checked(
        self,
    ):
        total = 0

        for (
            relative,
            scope,
            producer,
            consumer,
        ) in TARGETS:

            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            function = find_function(
                tree,
                scope,
            )


            closes = calls_named(
                function,
                (
                    f"{producer}."
                    "stdout.close"
                ),
            )

            producer_waits = (
                calls_named(
                    function,
                    f"{producer}.wait",
                )
            )

            consumer_completion = (
                calls_named(
                    function,
                    f"{consumer}.communicate",
                )
                + calls_named(
                    function,
                    f"{consumer}.wait",
                )
            )

            checks = []

            for node in ast.walk(
                function
            ):
                if not (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == "check_pipeline_returncodes"
                    and len(node.args) == 2
                    and isinstance(
                        node.args[0],
                        ast.Name,
                    )
                    and isinstance(
                        node.args[1],
                        ast.Name,
                    )
                    and node.args[0].id
                    == producer
                    and node.args[1].id
                    == consumer
                ):
                    continue

                checks.append(node)


            self.assertGreaterEqual(
                len(closes),
                1,
                (
                    relative,
                    scope,
                    "producer stdout close",
                ),
            )

            self.assertGreaterEqual(
                len(consumer_completion),
                1,
                (
                    relative,
                    scope,
                    "consumer completion",
                ),
            )

            self.assertGreaterEqual(
                len(producer_waits),
                1,
                (
                    relative,
                    scope,
                    "producer wait",
                ),
            )

            self.assertEqual(
                len(checks),
                1,
                (
                    relative,
                    scope,
                    "pipeline check",
                ),
            )

            total += 1


        self.assertEqual(
            total,
            6,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
