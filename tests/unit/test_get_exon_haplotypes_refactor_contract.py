import ast
import copy
import inspect
import unittest

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class GetExonHaplotypesRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "get_exon_haplotypes",
            ),
            "get_exon_haplotypes must be exposed at module level",
        )

        return typing_core.get_exon_haplotypes


    # ========================================================
    # Structure du helper
    # ========================================================

    def test_helper_is_module_level(self):
        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_makes_gene_vars_explicit(self):
        helper = self.helper()

        signature = inspect.signature(
            helper
        )

        self.assertEqual(
            list(signature.parameters),
            [
                "ht",
                "exons",
                "gene_vars",
            ],
        )

        for parameter in signature.parameters.values():
            self.assertIs(
                parameter.default,
                inspect.Parameter.empty,
            )


    # ========================================================
    # Comportement historique
    # ========================================================

    def test_empty_exons_returns_empty_list(self):
        helper = self.helper()

        result = helper(
            "10-100",
            [],
            {},
        )

        self.assertEqual(
            result,
            [],
        )


    def test_non_overlapping_exon_is_ignored(self):
        helper = self.helper()

        result = helper(
            "10-100",
            [
                [200, 300],
            ],
            {},
        )

        self.assertEqual(
            result,
            [],
        )


    def test_plain_haplotype_is_clipped_to_exon(self):
        helper = self.helper()

        result = helper(
            "10-100",
            [
                [20, 80],
            ],
            {},
        )

        self.assertEqual(
            result,
            [
                "20-80",
            ],
        )


    def test_multiple_exons_preserve_order(self):
        helper = self.helper()

        result = helper(
            "10-100",
            [
                [20, 30],
                [40, 50],
                [70, 90],
            ],
            {},
        )

        self.assertEqual(
            result,
            [
                "20-30",
                "40-50",
                "70-90",
            ],
        )


    def test_internal_single_variant_is_preserved(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                30,
                "A",
            ],
        }

        result = helper(
            "10-v1-100",
            [
                [20, 80],
            ],
            gene_vars,
        )

        self.assertEqual(
            result,
            [
                "20-v1-80",
            ],
        )


    def test_variant_outside_clipped_exon_is_removed(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                30,
                "A",
            ],
        }

        result = helper(
            "10-v1-100",
            [
                [40, 80],
            ],
            gene_vars,
        )

        self.assertEqual(
            result,
            [
                "40-80",
            ],
        )


    def test_deletion_crossing_left_boundary_keeps_historical_boundary(self):
        helper = self.helper()

        gene_vars = {
            "d1": [
                "deletion",
                30,
                "20",
            ],
        }

        result = helper(
            "10-d1-100",
            [
                [35, 80],
            ],
            gene_vars,
        )

        # Historical implementation advances the
        # clipped left boundary to left + deletion length.
        self.assertEqual(
            result,
            [
                "50-80",
            ],
        )


    def test_deletion_crossing_right_boundary_keeps_historical_boundary(self):
        helper = self.helper()

        gene_vars = {
            "d1": [
                "deletion",
                60,
                "20",
            ],
        }

        result = helper(
            "10-d1-100",
            [
                [20, 70],
            ],
            gene_vars,
        )

        # Historical implementation moves the right
        # boundary to the calculated deletion left edge.
        self.assertEqual(
            result,
            [
                "20-59",
            ],
        )


    def test_inputs_are_not_mutated(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                30,
                "A",
            ],
        }

        exons = [
            [20, 80],
        ]

        original_gene_vars = copy.deepcopy(
            gene_vars
        )

        original_exons = copy.deepcopy(
            exons
        )

        ht = "10-v1-100"

        helper(
            ht,
            exons,
            gene_vars,
        )

        self.assertEqual(
            ht,
            "10-v1-100",
        )

        self.assertEqual(
            exons,
            original_exons,
        )

        self.assertEqual(
            gene_vars,
            original_gene_vars,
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

        return [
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
                == "get_exon_haplotypes"
            )
        ]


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
                == "get_exon_haplotypes"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_four_calls(self):
        calls = self.typing_calls()

        self.assertEqual(
            len(calls),
            4,
        )


    def test_typing_passes_gene_vars_explicitly_to_all_calls(self):
        calls = sorted(
            self.typing_calls(),
            key=lambda node: (
                node.lineno,
                node.col_offset,
            ),
        )

        self.assertEqual(
            len(calls),
            4,
        )

        expected = [
            [
                "positive_ht",
                "ref_primary_exons",
                "gene_vars",
            ],
            [
                "positive_ht",
                "ref_exons",
                "gene_vars",
            ],
            [
                "positive_ht",
                "ref_primary_exons",
                "gene_vars",
            ],
            [
                "positive_ht",
                "ref_exons",
                "gene_vars",
            ],
        ]

        observed = []

        for call in calls:

            self.assertEqual(
                call.keywords,
                [],
            )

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


if __name__ == "__main__":
    unittest.main()
