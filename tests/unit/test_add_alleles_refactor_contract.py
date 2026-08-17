import ast
import copy
import inspect
import unittest

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class AddAllelesRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "add_alleles",
            ),
            "add_alleles must be exposed at module level",
        )

        return typing_core.add_alleles


    # ========================================================
    # Structure
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_makes_all_closure_state_explicit(self):

        helper = self.helper()

        signature = inspect.signature(
            helper
        )

        self.assertEqual(
            list(signature.parameters),
            [
                "alleles",
                "allele",
                "Gene_counts",
                "Gene_cmpt",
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

    def test_new_allele_initializes_count(self):

        helper = self.helper()

        gene_counts = {}
        gene_cmpt = {}

        result = helper(
            {
                "A*01",
                "B*02",
            },
            "A*01",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            gene_counts,
            {
                "A*01": 1,
            },
        )

        self.assertIsNone(
            result
        )


    def test_existing_allele_count_is_incremented(self):

        helper = self.helper()

        gene_counts = {
            "A*01": 4,
        }

        gene_cmpt = {}

        helper(
            {
                "A*01",
            },
            "A*01",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            gene_counts,
            {
                "A*01": 5,
            },
        )


    def test_component_is_sorted_before_key_creation(self):

        helper = self.helper()

        gene_counts = {}
        gene_cmpt = {}

        helper(
            [
                "B*02",
                "A*01",
                "C*03",
            ],
            "A*01",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            gene_cmpt,
            {
                "A*01-B*02-C*03": 1,
            },
        )


    def test_existing_component_count_is_incremented(self):

        helper = self.helper()

        gene_counts = {}

        gene_cmpt = {
            "A*01-B*02": 7,
        }

        helper(
            [
                "B*02",
                "A*01",
            ],
            "B*02",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            gene_cmpt,
            {
                "A*01-B*02": 8,
            },
        )


    def test_both_dictionaries_are_mutated_in_place(self):

        helper = self.helper()

        gene_counts = {}
        gene_cmpt = {}

        counts_id = id(
            gene_counts
        )

        cmpt_id = id(
            gene_cmpt
        )

        helper(
            [
                "B",
                "A",
            ],
            "A",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            id(gene_counts),
            counts_id,
        )

        self.assertEqual(
            id(gene_cmpt),
            cmpt_id,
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
                "A-B": 1,
            },
        )


    def test_existing_unrelated_entries_are_preserved(self):

        helper = self.helper()

        gene_counts = {
            "existing": 9,
        }

        gene_cmpt = {
            "existing-component": 12,
        }

        helper(
            [
                "B",
                "A",
            ],
            "A",
            gene_counts,
            gene_cmpt,
        )

        self.assertEqual(
            gene_counts,
            {
                "existing": 9,
                "A": 1,
            },
        )

        self.assertEqual(
            gene_cmpt,
            {
                "existing-component": 12,
                "A-B": 1,
            },
        )


    def test_alleles_input_is_not_mutated(self):

        helper = self.helper()

        alleles = [
            "B",
            "A",
        ]

        before = copy.deepcopy(
            alleles
        )

        helper(
            alleles,
            "A",
            {},
            {},
        )

        self.assertEqual(
            alleles,
            before,
        )


    def test_empty_allele_collection_keeps_historical_empty_component(self):

        helper = self.helper()

        gene_counts = {}
        gene_cmpt = {}

        helper(
            [],
            "A",
            gene_counts,
            gene_cmpt,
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
                "": 1,
            },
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
                == "add_alleles"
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
                == "add_alleles"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_two_calls(self):

        calls = self.typing_calls()

        self.assertEqual(
            len(calls),
            2,
        )


    def test_typing_passes_all_closure_state_explicitly(self):

        calls = sorted(
            self.typing_calls(),
            key=lambda node: (
                node.lineno,
                node.col_offset,
            ),
        )

        self.assertEqual(
            len(calls),
            2,
        )

        expected = [
            [
                "alleles",
                "allele",
                "Gene_counts",
                "Gene_cmpt",
            ],
            [
                "alleles",
                "allele",
                "Gene_counts",
                "Gene_cmpt",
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
