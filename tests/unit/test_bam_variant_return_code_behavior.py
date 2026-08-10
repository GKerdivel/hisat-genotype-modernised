"""Behavioral tests for phase 6.9B2B fail-fast blocking commands."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from unittest import mock

from hisatgenotype_modules import _legacy_cli
from hisatgenotype_tools import hisatgenotype_legacy
from hisatgenotype_tools import hisatgenotype_call_variants


class BamVariantReturnCodeBehaviorTests(
    unittest.TestCase
):
    def test_legacy_cli_index_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            1,
            ["samtools", "index", "sample.bam"],
        )

        with mock.patch.object(
            _legacy_cli,
            "run_command",
            side_effect=error,
        ) as runner:
            with self.assertRaises(
                subprocess.CalledProcessError
            ):
                _legacy_cli.index_bam(
                    "sample.bam",
                    False,
                )

        runner.assert_called_once()

        args, kwargs = runner.call_args

        self.assertEqual(
            args[0],
            [
                "samtools",
                "index",
                "sample.bam",
            ],
        )

        self.assertIs(
            kwargs["check"],
            True,
        )

    def test_legacy_tool_index_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            1,
            ["samtools", "index", "sample.bam"],
        )

        with mock.patch.object(
            hisatgenotype_legacy,
            "run_command",
            side_effect=error,
        ) as runner:
            with self.assertRaises(
                subprocess.CalledProcessError
            ):
                hisatgenotype_legacy.index_bam(
                    "sample.bam",
                    False,
                )

        runner.assert_called_once()

        args, kwargs = runner.call_args

        self.assertEqual(
            args[0],
            [
                "samtools",
                "index",
                "sample.bam",
            ],
        )

        self.assertIs(
            kwargs["check"],
            True,
        )

    def test_variant_sort_failure_prevents_downstream_commands(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                error = subprocess.CalledProcessError(
                    2,
                    ["samtools", "sort"],
                )

                with mock.patch.object(
                    hisatgenotype_call_variants,
                    "run_command",
                    side_effect=error,
                ) as runner, mock.patch.object(
                    hisatgenotype_call_variants,
                    "spawn_command",
                ) as spawn:

                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        hisatgenotype_call_variants.samtools_caller(
                            bam_fname="sample.bam",
                            genome_fname="genome.fa",
                            opts=[
                                [],
                                [],
                                [],
                            ],
                            threads=1,
                        )

                self.assertEqual(
                    runner.call_count,
                    1,
                )

                command = (
                    runner.call_args.args[0]
                )

                self.assertEqual(
                    command[0:2],
                    [
                        "samtools",
                        "sort",
                    ],
                )

                self.assertIs(
                    runner.call_args.kwargs[
                        "check"
                    ],
                    True,
                )

                spawn.assert_not_called()

            finally:
                os.chdir(previous)

    def test_variant_genome_index_failure_prevents_bcftools(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                # Existing sorted BAM skips the first
                # blocking command so the test reaches
                # the FASTA-index prerequisite.
                open(
                    "sorted_sample.bam",
                    "wb",
                ).close()

                error = subprocess.CalledProcessError(
                    3,
                    [
                        "samtools",
                        "faidx",
                        "genome.fa",
                    ],
                )

                with mock.patch.object(
                    hisatgenotype_call_variants,
                    "run_command",
                    side_effect=error,
                ) as runner, mock.patch.object(
                    hisatgenotype_call_variants,
                    "spawn_command",
                ) as spawn:

                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        hisatgenotype_call_variants.samtools_caller(
                            bam_fname="sample.bam",
                            genome_fname="genome.fa",
                            opts=[
                                [],
                                [],
                                [],
                            ],
                            threads=1,
                        )

                self.assertEqual(
                    runner.call_count,
                    1,
                )

                self.assertEqual(
                    runner.call_args.args[0],
                    [
                        "samtools",
                        "faidx",
                        "genome.fa",
                    ],
                )

                self.assertIs(
                    runner.call_args.kwargs[
                        "check"
                    ],
                    True,
                )

                spawn.assert_not_called()

            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
