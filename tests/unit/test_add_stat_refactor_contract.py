import ast
import inspect
import io
import unittest
from contextlib import redirect_stderr

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class AddStatRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "add_stat",
            ),
            "add_stat must be exposed at module level",
        )

        return typing_core.add_stat


    # ========================================================
    # Structure
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_preserves_positional_parameters_and_exposes_closure(self):

        helper = self.helper()

        signature = inspect.signature(
            helper
        )

        parameters = list(
            signature.parameters.values()
        )

        self.assertEqual(
            [
                parameter.name
                for parameter in parameters
            ],
            [
                "Gene_cmpt",
                "Gene_counts",
                "Gene_count_per_read",
                "include_alleles",
                "prev_read_id",
                "verbose",
            ],
        )

        self.assertEqual(
            parameters[0].kind,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )

        self.assertEqual(
            parameters[1].kind,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )

        self.assertEqual(
            parameters[2].kind,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )

        self.assertEqual(
            parameters[3].kind,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )

        self.assertEqual(
            parameters[4].kind,
            inspect.Parameter.KEYWORD_ONLY,
        )

        self.assertEqual(
            parameters[5].kind,
            inspect.Parameter.KEYWORD_ONLY,
        )

        self.assertEqual(
            parameters[3].default,
            set(),
        )

        self.assertIs(
            parameters[4].default,
            inspect.Parameter.empty,
        )

        self.assertIs(
            parameters[5].default,
            inspect.Parameter.empty,
        )


    # ========================================================
    # Comportement
    # ========================================================

    def test_empty_per_read_counts_returns_empty_string(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        result = helper(
            gene_cmpt,
            gene_counts,
            {},
            prev_read_id="read-1",
            verbose=0,
        )

        self.assertEqual(
            result,
            "",
        )

        self.assertEqual(
            gene_cmpt,
            {},
        )

        self.assertEqual(
            gene_counts,
            {},
        )


    def test_single_best_allele_updates_counts_and_component(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        result = helper(
            gene_cmpt,
            gene_counts,
            {
                "A": 5,
                "B": 2,
            },
            prev_read_id="read-1",
            verbose=0,
        )

        self.assertEqual(
            result,
            "A",
        )

        self.assertEqual(
            gene_counts,
            {
                "A": 1,
            },
        )

        self.assertEqual(
            gene_cmpt,
            {
                "A": 1,
            },
        )


    def test_tied_best_alleles_are_sorted_into_component(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        result = helper(
            gene_cmpt,
            gene_counts,
            {
                "B": 5,
                "A": 5,
                "C": 2,
            },
            prev_read_id="read-2",
            verbose=0,
        )

        self.assertEqual(
            result,
            "A-B",
        )

        self.assertEqual(
            gene_counts,
            {
                "A": 1,
                "B": 1,
            },
        )

        self.assertEqual(
            gene_cmpt,
            {
                "A-B": 1,
            },
        )


    def test_existing_counts_are_incremented(self):

        helper = self.helper()

        gene_cmpt = {
            "A-B": 4,
        }

        gene_counts = {
            "A": 7,
            "B": 2,
        }

        result = helper(
            gene_cmpt,
            gene_counts,
            {
                "A": 10,
                "B": 10,
            },
            prev_read_id="read-3",
            verbose=0,
        )

        self.assertEqual(
            result,
            "A-B",
        )

        self.assertEqual(
            gene_counts,
            {
                "A": 8,
                "B": 3,
            },
        )

        self.assertEqual(
            gene_cmpt,
            {
                "A-B": 5,
            },
        )


    def test_include_alleles_filters_best_candidates(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        result = helper(
            gene_cmpt,
            gene_counts,
            {
                "A": 5,
                "B": 5,
                "C": 2,
            },
            {
                "B",
            },
            prev_read_id="read-4",
            verbose=0,
        )

        self.assertEqual(
            result,
            "B",
        )

        self.assertEqual(
            gene_counts,
            {
                "B": 1,
            },
        )

        self.assertEqual(
            gene_cmpt,
            {
                "B": 1,
            },
        )


    def test_filter_can_remove_all_best_candidates(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        result = helper(
            gene_cmpt,
            gene_counts,
            {
                "A": 5,
                "B": 2,
            },
            {
                "B",
            },
            prev_read_id="read-5",
            verbose=0,
        )

        # B is permitted but is not tied for max_count.
        self.assertEqual(
            result,
            "",
        )

        self.assertEqual(
            gene_counts,
            {},
        )

        self.assertEqual(
            gene_cmpt,
            {},
        )


    def test_mutates_dictionaries_in_place(self):

        helper = self.helper()

        gene_cmpt = {}
        gene_counts = {}

        cmpt_id = id(
            gene_cmpt
        )

        counts_id = id(
            gene_counts
        )

        helper(
            gene_cmpt,
            gene_counts,
            {
                "A": 3,
            },
            prev_read_id="read-6",
            verbose=0,
        )

        self.assertEqual(
            id(gene_cmpt),
            cmpt_id,
        )

        self.assertEqual(
            id(gene_counts),
            counts_id,
        )


    def test_verbose_zero_does_not_write_stderr(self):

        helper = self.helper()

        stderr = io.StringIO()

        with redirect_stderr(
            stderr
        ):
            helper(
                {},
                {},
                {
                    "A": 3,
                },
                prev_read_id="read-7",
                verbose=0,
            )

        self.assertEqual(
            stderr.getvalue(),
            "",
        )


    # ========================================================
    # Structure de typing()
    # ========================================================

    def typing_tree(self):

        source = inspect.getsource(
            typing_core.typing
        )

        return ast.parse(
            source
        )


    def typing_calls(self):

        tree = self.typing_tree()

        return sorted(
            [
                node
                for node in ast.walk(tree)
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and isinstance(
                        node.func,
                        ast.Name,
                    )
                    and node.func.id
                    == "add_stat"
                )
            ],
            key=lambda node: (
                node.lineno,
                node.col_offset,
            ),
        )


    def test_typing_no_longer_defines_nested_copy(self):

        tree = self.typing_tree()

        nested = [
            node
            for node in ast.walk(tree)
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == "add_stat"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_seven_calls(self):

        self.assertEqual(
            len(
                self.typing_calls()
            ),
            7,
        )


    def test_typing_preserves_historical_positional_arguments(self):

        calls = self.typing_calls()

        self.assertEqual(
            len(calls),
            7,
        )

        expected = [
            [
                "Gene_primary_exons_cmpt",
                "Gene_primary_exons_counts",
                "Gene_primary_exons_count_per_read",
                "primary_exon_allele_rep_set",
            ],
            [
                "Gene_exons_cmpt",
                "Gene_exons_counts",
                "Gene_exons_count_per_read",
                "allele_rep_set",
            ],
            [
                "Gene_cmpt",
                "Gene_counts",
                "Gene_count_per_read",
            ],
            [
                "Gene_cmpt",
                "Gene_counts",
                "Gene_count_per_read",
            ],
            [
                "Gene_primary_exons_cmpt",
                "Gene_primary_exons_counts",
                "Gene_primary_exons_count_per_read",
                "primary_exon_allele_rep_set",
            ],
            [
                "Gene_exons_cmpt",
                "Gene_exons_counts",
                "Gene_exons_count_per_read",
                "allele_rep_set",
            ],
            [
                "Gene_cmpt",
                "Gene_counts",
                "Gene_count_per_read",
            ],
        ]

        observed = []

        for call in calls:

            observed.append(
                [
                    arg.id
                    if isinstance(
                        arg,
                        ast.Name,
                    )
                    else None
                    for arg in call.args
                ]
            )

        self.assertEqual(
            observed,
            expected,
        )


    def test_typing_passes_closure_state_as_keywords_to_all_calls(self):

        calls = self.typing_calls()

        self.assertEqual(
            len(calls),
            7,
        )

        for call in calls:

            self.assertEqual(
                [
                    keyword.arg
                    for keyword in call.keywords
                ],
                [
                    "prev_read_id",
                    "verbose",
                ],
            )

            self.assertEqual(
                [
                    keyword.value.id
                    if isinstance(
                        keyword.value,
                        ast.Name,
                    )
                    else None
                    for keyword in call.keywords
                ],
                [
                    "prev_read_id",
                    "verbose",
                ],
            )


if __name__ == "__main__":
    unittest.main()
