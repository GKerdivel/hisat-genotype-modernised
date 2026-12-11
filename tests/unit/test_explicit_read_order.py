"""Preserve the CLI mate order when extraction is bypassed."""

from argparse import Namespace
import unittest
from unittest import mock

from hisatgenotype_modules import _legacy_cli as cli


class ExplicitReadOrderTests(unittest.TestCase):
    def test_pass_extract_preserves_explicit_mate_order(self):
        r1 = "/fixture/sample_1.fq"
        r2 = "/fixture/sample_2.fq"
        args = Namespace(
            base_fname="hla", locus_list="A", aligner="hisat2",
            extract_whole=False, only_locus_list="", verbose=False,
            verbose_level=0, debug="", partial=True, read_len=100,
            fragment_len=300, skip_fragment_regions="", display_alleles="",
            already_extract=True, keep_extract=False, out_dir="/output",
            ix_dir="/index", read_dir="/fixture", paired=True,
            read_fname_U="", read_fname_1="sample_1.fq",
            read_fname_2="sample_2.fq", alignment_fname="", fastq=True,
            graph_index=True, force_build_index=False, random_seed=1,
            threads=1, threads_aprocess=1, genotype_genome="",
            simulate_interval=10, best_alleles=False, num_editdist=2,
            perbase_errorrate=0.0, perbase_snprate=0.0, assembly=False,
            output_base="assembly_graph", error_correction=True,
            keep_alignment=False, discordant=False, type_primary_exons=False,
            remove_low_abundance_alleles=True, assembly_verbose=False,
            output_allele_counts=False,
        )
        pool = mock.Mock()
        pool.apply_async.return_value.get.return_value = None

        with (
            mock.patch.object(cli, "_create_process_pool", return_value=pool),
            mock.patch.object(cli.glob, "glob", return_value=[r2, r1]),
            mock.patch.object(cli.os.path, "exists", return_value=True),
            mock.patch.object(cli.os.path, "isfile", return_value=True),
            mock.patch.object(cli.random, "seed"),
            mock.patch.object(cli, "open", mock.mock_open(), create=True),
        ):
            cli.typing_process(args)

        pool.apply_async.assert_called_once()
        job = pool.apply_async.call_args
        self.assertIs(job.args[0], cli.genotyping_locus)
        self.assertEqual(job.kwargs["args"][7], [r1, r2])
        self.assertTrue(args.keep_extract)
