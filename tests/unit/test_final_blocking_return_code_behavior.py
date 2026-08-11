"""Behavioral tests for phase 6.9B2C blocking command hardening."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hisatgenotype_tools import (
    hisatgenotype_build_genome as build_genome,
)
from hisatgenotype_tools import (
    hisatgenotype_extract_RBG as extract_rbg,
)


ROOT = Path(__file__).resolve().parents[2]

HLA_CYP_SOURCE = (
    ROOT
    / "etc"
    / "hisatgenotype_hla_cyp.py"
)


def load_hla_cyp():
    """Load the historical etc script without executing its CLI."""

    modules_dir = (
        ROOT
        / "hisatgenotype_modules"
    )

    original_path = list(
        sys.path
    )

    try:
        # hisatgenotype_hla_cyp.py still imports
        # legacy compatibility modules such as
        # hisatgenotype_args by their top-level name.
        sys.path.insert(
            0,
            str(modules_dir),
        )

        spec = (
            importlib.util
            .spec_from_file_location(
                "_hisatgenotype_hla_cyp_behavior",
                HLA_CYP_SOURCE,
            )
        )

        if (
            spec is None
            or spec.loader is None
        ):
            raise RuntimeError(
                "Unable to load "
                "hisatgenotype_hla_cyp.py"
            )

        module = (
            importlib.util
            .module_from_spec(spec)
        )

        spec.loader.exec_module(
            module
        )

    finally:
        sys.path[:] = (
            original_path
        )

    return module


def call_hla_genotyping(module):
    """
    Enter genotyping() with the minimum arguments needed to exercise
    its initial GRCh38 preparation path.
    """

    return module.genotyping(
        base_fname="hla",
        reference_type="gene",
        hla_list=["A"],
        partial=True,
        aligners=[
            ["hisat2", "graph"],
        ],
        read_fname=[],
        alignment_fname="",
        threads=1,
        simulate_interval=1,
        enable_coverage=False,
        best_alleles=False,
        exclude_allele_list=[],
        default_allele_list=[],
        num_mismatch=0,
        verbose=False,
        daehwan_debug=False,
    )


class FinalBlockingReturnCodeBehaviorTests(
    unittest.TestCase
):
    def setUp(self):
        # Isolate the B2C target commands from the
        # unrelated legacy preflight compatibility issue:
        #
        # build_genotype_genome() currently calls
        # download_genome_and_index() without destination,
        # while the modern helper requires one.
        self._genome_preflight_patch = (
            mock.patch.object(
                build_genome.typing_common,
                "download_genome_and_index",
                return_value=None,
            )
        )

        self._genome_preflight_patch.start()

        self.addCleanup(
            self._genome_preflight_patch.stop
        )

        # build_genotype_genome() reads genome.fa
        # immediately after the download preflight.
        # These tests stop at the target wget, so a
        # minimal empty genome structure is sufficient.
        self._read_genome_patch = (
            mock.patch.object(
                build_genome.typing_common,
                "read_genome",
                return_value=(
                    {},
                    [],
                    [],
                ),
            )
        )

        self._read_genome_patch.start()

        self.addCleanup(
            self._read_genome_patch.stop
        )

    def test_clinvar_download_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            8,
            [
                "wget",
                "ftp://ftp.ncbi.nlm.nih.gov/"
                "pub/clinvar/vcf_GRCh38/"
                "archive/2017/"
                "clinvar_20170404.vcf.gz",
            ],
        )

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                with mock.patch.object(
                    build_genome.typing_common,
                    "check_files",
                    return_value=False,
                ), mock.patch.object(
                    build_genome,
                    "run_command",
                    side_effect=error,
                ) as runner, mock.patch.object(
                    build_genome,
                    "spawn_command",
                ) as spawn:

                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        build_genome.build_genotype_genome(
                            base_fname="genotype_genome",
                            inter_gap=30,
                            intra_gap=50,
                            threads=1,
                            database_list=[],
                            use_clinvar=True,
                            use_commonvar=False,
                            aligner="hisat2",
                            graph_index=False,
                            verbose=False,
                        )

                self.assertEqual(
                    runner.call_count,
                    1,
                )

                argv = runner.call_args.args[0]

                self.assertEqual(
                    argv[0],
                    "wget",
                )

                self.assertIn(
                    "clinvar_20170404.vcf.gz",
                    argv[1],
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

    def test_commonvar_download_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            8,
            [
                "wget",
                "http://hgdownload.cse.ucsc.edu/"
                "goldenPath/hg38/database/"
                "snp144Common.txt.gz",
            ],
        )

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                with mock.patch.object(
                    build_genome.typing_common,
                    "check_files",
                    return_value=False,
                ), mock.patch.object(
                    build_genome,
                    "run_command",
                    side_effect=error,
                ) as runner, mock.patch.object(
                    build_genome,
                    "spawn_command",
                ) as spawn:

                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        build_genome.build_genotype_genome(
                            base_fname="genotype_genome",
                            inter_gap=30,
                            intra_gap=50,
                            threads=1,
                            database_list=[],
                            use_clinvar=False,
                            use_commonvar=True,
                            aligner="hisat2",
                            graph_index=False,
                            verbose=False,
                        )

                self.assertEqual(
                    runner.call_count,
                    1,
                )

                argv = runner.call_args.args[0]

                self.assertEqual(
                    argv[0],
                    "wget",
                )

                self.assertIn(
                    "snp144Common.txt.gz",
                    argv[1],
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

    def test_clustalo_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            4,
            ["clustalo"],
        )

        with mock.patch.object(
            extract_rbg,
            "run_command",
            side_effect=error,
        ) as runner:

            with self.assertRaises(
                subprocess.CalledProcessError
            ):
                extract_rbg.run_clustalo(
                    "sample.fasta"
                )

        runner.assert_called_once()

        argv = runner.call_args.args[0]

        self.assertEqual(
            argv[0],
            "clustalo",
        )

        self.assertIn(
            "--in=sample.fasta",
            argv,
        )

        self.assertIn(
            "--full",
            argv,
        )

        self.assertIs(
            runner.call_args.kwargs[
                "check"
            ],
            True,
        )

    def test_clustalo_pile_failure_propagates(
        self,
    ):
        error = subprocess.CalledProcessError(
            4,
            ["clustalo"],
        )

        with mock.patch.object(
            extract_rbg,
            "run_command",
            side_effect=error,
        ) as runner:

            with self.assertRaises(
                subprocess.CalledProcessError
            ):
                extract_rbg.run_clustalo_pile(
                    "sample.fasta"
                )

        runner.assert_called_once()

        argv = runner.call_args.args[0]

        self.assertEqual(
            argv[0],
            "clustalo",
        )

        self.assertIn(
            "--in=sample.fasta",
            argv,
        )

        self.assertIn(
            "--pileup",
            argv,
        )

        self.assertIs(
            runner.call_args.kwargs[
                "check"
            ],
            True,
        )

    def test_hla_required_git_clone_failure_propagates(
        self,
    ):
        hla_cyp = load_hla_cyp()

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                error = (
                    subprocess.CalledProcessError(
                        128,
                        [
                            "git",
                            "clone",
                            "https://github.com/"
                            "jrob119/IMGTHLA.git",
                        ],
                    )
                )

                with mock.patch.object(
                    hla_cyp,
                    "run_command",
                    side_effect=error,
                ) as runner:

                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        call_hla_genotyping(
                            hla_cyp
                        )

                self.assertEqual(
                    runner.call_count,
                    1,
                )

                self.assertEqual(
                    runner.call_args.args[0],
                    [
                        "git",
                        "clone",
                        "https://github.com/"
                        "jrob119/IMGTHLA.git",
                    ],
                )

                self.assertIs(
                    runner.call_args.kwargs[
                        "check"
                    ],
                    True,
                )

            finally:
                os.chdir(previous)

    def test_hla_cleanup_failure_is_best_effort(
        self,
    ):
        hla_cyp = load_hla_cyp()

        calls = []

        def fake_runner(argv, **kwargs):
            argv = list(argv)

            calls.append(
                (
                    argv,
                    dict(kwargs),
                )
            )

            index = len(calls)

            if index == 1:
                self.assertEqual(
                    argv[0],
                    "wget",
                )

                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            if index == 2:
                self.assertEqual(
                    argv,
                    [
                        "tar",
                        "xvzf",
                        "grch38.tar.gz",
                    ],
                )

                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            if index == 3:
                self.assertEqual(
                    argv,
                    [
                        "rm",
                        "grch38.tar.gz",
                    ],
                )

                self.assertIs(
                    kwargs["check"],
                    False,
                )

                # The cleanup fails but must not stop
                # genotyping().
                return subprocess.CompletedProcess(
                    argv,
                    1,
                )

            if index == 4:
                self.assertEqual(
                    argv[-1],
                    "grch38/genome",
                )

                self.assertIs(
                    kwargs["check"],
                    True,
                )

                # Deliberately stop here. Reaching this
                # command proves the failed rm was ignored.
                raise subprocess.CalledProcessError(
                    9,
                    argv,
                )

            self.fail(
                "Unexpected command: "
                + repr(argv)
            )

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                # Prevent the unrelated IMGTHLA clone so
                # the test starts directly at GRCh38.
                Path("IMGTHLA").mkdir()

                with mock.patch.object(
                    hla_cyp,
                    "run_command",
                    side_effect=fake_runner,
                ):
                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        call_hla_genotyping(
                            hla_cyp
                        )

            finally:
                os.chdir(previous)

        self.assertEqual(
            len(calls),
            4,
        )

        self.assertEqual(
            calls[2][0],
            [
                "rm",
                "grch38.tar.gz",
            ],
        )

        self.assertIs(
            calls[2][1]["check"],
            False,
        )

        self.assertIs(
            calls[3][1]["check"],
            True,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
