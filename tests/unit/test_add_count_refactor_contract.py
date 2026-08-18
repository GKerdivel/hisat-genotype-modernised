import ast
import inspect
import unittest
from unittest import mock

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class AddCountRefactorContractTests(unittest.TestCase):

    def helper(self):

        self.assertTrue(
            hasattr(
                typing_core,
                "add_count",
            ),
            "add_count must be exposed at module level",
        )

        return typing_core.add_count


    def call_helper(
        self,
        count_per_read,
        ht,
        add,
        *,
        Genes=None,
        Links=None,
        base_fname="sample",
        gene="G",
        gene_var_list=None,
        gene_var_maxrights=None,
        gene_vars=None,
        ref_allele="REF",
    ):

        helper = self.helper()

        if Genes is None:
            Genes = {
                "G": {
                    "REF": None,
                    "A": None,
                    "B": None,
                },
            }

        if Links is None:
            Links = {}

        if gene_var_list is None:
            gene_var_list = []

        if gene_var_maxrights is None:
            gene_var_maxrights = {}

        if gene_vars is None:
            gene_vars = {}

        return helper(
            count_per_read,
            ht,
            add,
            Genes=Genes,
            Links=Links,
            base_fname=base_fname,
            gene=gene,
            gene_var_list=gene_var_list,
            gene_var_maxrights=gene_var_maxrights,
            gene_vars=gene_vars,
            ref_allele=ref_allele,
        )


    # ========================================================
    # Structure
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_preserves_historical_parameters(self):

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
                "count_per_read",
                "ht",
                "add",
                "Genes",
                "Links",
                "base_fname",
                "gene",
                "gene_var_list",
                "gene_var_maxrights",
                "gene_vars",
                "ref_allele",
            ],
        )

        for parameter in parameters[:3]:

            self.assertEqual(
                parameter.kind,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )

            self.assertIs(
                parameter.default,
                inspect.Parameter.empty,
            )

        for parameter in parameters[3:]:

            self.assertEqual(
                parameter.kind,
                inspect.Parameter.KEYWORD_ONLY,
            )

            self.assertIs(
                parameter.default,
                inspect.Parameter.empty,
            )


    # ========================================================
    # Comportement historique
    # ========================================================

    def test_genome_single_count_sets_value_to_add_and_returns_none(self):

        counts = {
            "A": 9,
        }

        result = self.call_helper(
            counts,
            "invalid-for-normal-path",
            3,
            base_fname="genome",
        )

        self.assertIsNone(
            result
        )

        self.assertEqual(
            counts,
            {
                "A": 3,
            },
        )


    def test_normal_path_updates_all_candidate_alleles(self):

        counts = {
            "A": 0,
            "B": 4,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "0-10",
                2,
            )

        self.assertEqual(
            result,
            2,
        )

        self.assertEqual(
            counts,
            {
                "A": 2,
                "B": 6,
            },
        )


    def test_internal_linked_variant_intersects_candidate_alleles(self):

        counts = {
            "A": 0,
            "B": 0,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "0-v1-10",
                1,
                Links={
                    "v1": {
                        "A",
                    },
                },
            )

        self.assertEqual(
            result,
            1,
        )

        self.assertEqual(
            counts,
            {
                "A": 1,
                "B": 0,
            },
        )


    def test_internal_novel_variant_does_not_filter_candidates(self):

        counts = {
            "A": 0,
            "B": 0,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "0-nv1-10",
                1,
            )

        self.assertEqual(
            result,
            2,
        )

        self.assertEqual(
            counts,
            {
                "A": 1,
                "B": 1,
            },
        )


    def test_external_overlapping_variant_excludes_linked_alleles(self):

        counts = {
            "A": 0,
            "B": 0,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "0-10",
                1,
                Links={
                    "v2": {
                        "A",
                    },
                },
                gene_var_list=[
                    (
                        5,
                        "v2",
                    ),
                ],
                gene_vars={
                    "v2": (
                        "single",
                        5,
                        "T",
                    ),
                },
            )

        self.assertEqual(
            result,
            1,
        )

        self.assertEqual(
            counts,
            {
                "A": 0,
                "B": 1,
            },
        )


    def test_external_deletion_overlap_uses_deletion_right_boundary(self):

        counts = {
            "A": 0,
            "B": 0,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "10-12",
                1,
                Links={
                    "vdel": {
                        "A",
                    },
                },
                gene_var_list=[
                    (
                        8,
                        "vdel",
                    ),
                ],
                gene_vars={
                    "vdel": (
                        "deletion",
                        8,
                        "5",
                    ),
                },
            )

        self.assertEqual(
            result,
            1,
        )

        self.assertEqual(
            counts,
            {
                "A": 0,
                "B": 1,
            },
        )


    def test_candidates_are_intersected_with_count_keys(self):

        counts = {
            "B": 5,
        }

        with mock.patch.object(
            typing_core.typing_common,
            "lower_bound",
            return_value=0,
        ):

            result = self.call_helper(
                counts,
                "0-10",
                2,
            )

        self.assertEqual(
            result,
            1,
        )

        self.assertEqual(
            counts,
            {
                "B": 7,
            },
        )


    def test_short_haplotype_preserves_assertion(self):

        helper = self.helper()

        with self.assertRaises(
            AssertionError
        ):

            helper(
                {
                    "A": 0,
                    "B": 0,
                },
                "10",
                1,
                Genes={
                    "G": {
                        "REF": None,
                        "A": None,
                        "B": None,
                    },
                },
                Links={},
                base_fname="sample",
                gene="G",
                gene_var_list=[],
                gene_var_maxrights={},
                gene_vars={},
                ref_allele="REF",
            )


    def test_reversed_haplotype_bounds_preserve_assertion(self):

        helper = self.helper()

        with self.assertRaises(
            AssertionError
        ):

            helper(
                {
                    "A": 0,
                    "B": 0,
                },
                "10-0",
                1,
                Genes={
                    "G": {
                        "REF": None,
                        "A": None,
                        "B": None,
                    },
                },
                Links={},
                base_fname="sample",
                gene="G",
                gene_var_list=[],
                gene_var_maxrights={},
                gene_vars={},
                ref_allele="REF",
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
                    and node.func.id == "add_count"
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
                and node.name == "add_count"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_six_calls(self):

        self.assertEqual(
            len(
                self.typing_calls()
            ),
            6,
        )


    def test_typing_preserves_historical_positional_arguments(self):

        calls = self.typing_calls()

        expected = [
            [
                "Gene_primary_exons_count_per_read",
                "exon_ht",
                1,
            ],
            [
                "Gene_exons_count_per_read",
                "exon_ht",
                1,
            ],
            [
                "Gene_count_per_read",
                "positive_ht",
                1,
            ],
            [
                "Gene_primary_exons_count_per_read",
                "exon_ht",
                1,
            ],
            [
                "Gene_exons_count_per_read",
                "exon_ht",
                1,
            ],
            [
                "Gene_count_per_read",
                "positive_ht",
                1,
            ],
        ]


        def value(node):

            if isinstance(
                node,
                ast.Name,
            ):
                return node.id

            if isinstance(
                node,
                ast.Constant,
            ):
                return node.value

            return None


        observed = [
            [
                value(arg)
                for arg in call.args
            ]
            for call in calls
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_typing_passes_closure_state_as_keywords(self):

        calls = self.typing_calls()

        expected = [
            "Genes",
            "Links",
            "base_fname",
            "gene",
            "gene_var_list",
            "gene_var_maxrights",
            "gene_vars",
            "ref_allele",
        ]

        for call in calls:

            self.assertEqual(
                [
                    keyword.arg
                    for keyword in call.keywords
                ],
                expected,
            )

            self.assertEqual(
                [
                    (
                        keyword.value.id
                        if isinstance(
                            keyword.value,
                            ast.Name,
                        )
                        else None
                    )
                    for keyword in call.keywords
                ],
                expected,
            )


    def test_typing_continues_to_ignore_return_values(self):

        tree = self.typing_tree()

        parents = {}

        for parent in ast.walk(
            tree
        ):

            for child in ast.iter_child_nodes(
                parent
            ):

                parents[
                    id(child)
                ] = parent


        calls = sorted(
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
                    and node.func.id == "add_count"
                )
            ],
            key=lambda node: (
                node.lineno,
                node.col_offset,
            ),
        )

        self.assertEqual(
            len(calls),
            6,
        )


        for call in calls:

            parent = parents.get(
                id(call)
            )

            self.assertIsInstance(
                parent,
                ast.Expr,
            )


if __name__ == "__main__":
    unittest.main()
