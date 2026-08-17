import ast
import inspect
import unittest
from unittest import mock

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class FakeNode:

    calls = []

    def __init__(self, *args):
        self.args = args
        type(self).calls.append(args)


class CreateAlleleNodeRefactorContractTests(unittest.TestCase):

    def setUp(self):
        FakeNode.calls = []


    def helper(self):

        self.assertTrue(
            hasattr(
                typing_core,
                "create_allele_node",
            ),
            "create_allele_node must be exposed at module level",
        )

        return typing_core.create_allele_node


    # ========================================================
    # Structure
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_makes_closure_state_explicit(self):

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
                "allele_name",
                "allele_nodes",
                "allele_vars",
                "gene_vars",
                "mpileup",
                "ref_seq",
                "simulation",
            ],
        )

        self.assertEqual(
            parameters[0].kind,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )

        for parameter in parameters[1:]:

            self.assertEqual(
                parameter.kind,
                inspect.Parameter.KEYWORD_ONLY,
            )

            self.assertIs(
                parameter.default,
                inspect.Parameter.empty,
            )


    # ========================================================
    # Cache historique
    # ========================================================

    def test_existing_node_is_returned_from_cache(self):

        helper = self.helper()

        cached = object()

        allele_nodes = {
            "A": cached,
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            result = helper(
                "A",
                allele_nodes=allele_nodes,
                allele_vars={},
                gene_vars={},
                mpileup={},
                ref_seq="ACGT",
                simulation=False,
            )

        self.assertIs(
            result,
            cached,
        )

        self.assertEqual(
            FakeNode.calls,
            [],
        )


    # ========================================================
    # Création sans variant
    # ========================================================

    def test_new_node_without_variants_preserves_reference_sequence(self):

        helper = self.helper()

        allele_nodes = {}
        gene_vars = {}
        mpileup = object()

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            result = helper(
                "A",
                allele_nodes=allele_nodes,
                allele_vars={},
                gene_vars=gene_vars,
                mpileup=mpileup,
                ref_seq="ACGT",
                simulation=True,
            )

        self.assertIsInstance(
            result,
            FakeNode,
        )

        self.assertEqual(
            len(FakeNode.calls),
            1,
        )

        args = FakeNode.calls[0]

        self.assertEqual(
            args[0],
            "A",
        )

        self.assertEqual(
            args[1],
            0,
        )

        self.assertEqual(
            args[2],
            list("ACGT"),
        )

        self.assertEqual(
            args[3],
            " " * 4,
        )

        self.assertEqual(
            args[4],
            [
                "",
                "",
                "",
                "",
            ],
        )

        self.assertEqual(
            args[5],
            "ACGT",
        )

        self.assertIs(
            args[6],
            gene_vars,
        )

        self.assertIs(
            args[7],
            mpileup,
        )

        self.assertIs(
            args[8],
            True,
        )


    def test_new_node_is_inserted_in_cache_and_returned(self):

        helper = self.helper()

        allele_nodes = {}

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            result = helper(
                "A",
                allele_nodes=allele_nodes,
                allele_vars={},
                gene_vars={},
                mpileup={},
                ref_seq="ACGT",
                simulation=False,
            )

        self.assertIs(
            allele_nodes["A"],
            result,
        )

        self.assertEqual(
            len(allele_nodes),
            1,
        )


    # ========================================================
    # Variants
    # ========================================================

    def test_single_variant_is_projected_into_sequence_and_var_track(self):

        helper = self.helper()

        gene_vars = {
            "v1": (
                "single",
                1,
                "T",
            ),
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            helper(
                "A",
                allele_nodes={},
                allele_vars={
                    "A": [
                        "v1",
                    ],
                },
                gene_vars=gene_vars,
                mpileup={},
                ref_seq="ACGT",
                simulation=False,
            )

        args = FakeNode.calls[0]

        self.assertEqual(
            args[2],
            [
                "A",
                "T",
                "G",
                "T",
            ],
        )

        self.assertEqual(
            args[4],
            [
                "",
                "v1",
                "",
                "",
            ],
        )


    def test_deletion_variant_is_projected_historically(self):

        helper = self.helper()

        gene_vars = {
            "vdel": (
                "deletion",
                1,
                "2",
            ),
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            helper(
                "A",
                allele_nodes={},
                allele_vars={
                    "A": [
                        "vdel",
                    ],
                },
                gene_vars=gene_vars,
                mpileup={},
                ref_seq="ACGT",
                simulation=False,
            )

        args = FakeNode.calls[0]

        self.assertEqual(
            args[2],
            [
                "A",
                "D",
                "D",
                "T",
            ],
        )

        self.assertEqual(
            args[4],
            [
                "",
                "vdel",
                "vdel",
                "",
            ],
        )


    def test_insertion_variant_keeps_historical_noop_projection(self):

        helper = self.helper()

        gene_vars = {
            "vins": (
                "insertion",
                2,
                "GG",
            ),
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            helper(
                "A",
                allele_nodes={},
                allele_vars={
                    "A": [
                        "vins",
                    ],
                },
                gene_vars=gene_vars,
                mpileup={},
                ref_seq="ACGT",
                simulation=False,
            )

        args = FakeNode.calls[0]

        self.assertEqual(
            args[2],
            list("ACGT"),
        )

        self.assertEqual(
            args[4],
            [
                "",
                "",
                "",
                "",
            ],
        )


    def test_unknown_variant_type_preserves_assertion(self):

        helper = self.helper()

        gene_vars = {
            "vx": (
                "unexpected",
                1,
                "X",
            ),
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            with self.assertRaises(
                AssertionError
            ):

                helper(
                    "A",
                    allele_nodes={},
                    allele_vars={
                        "A": [
                            "vx",
                        ],
                    },
                    gene_vars=gene_vars,
                    mpileup={},
                    ref_seq="ACGT",
                    simulation=False,
                )


    def test_out_of_range_variant_position_preserves_assertion(self):

        helper = self.helper()

        gene_vars = {
            "v1": (
                "single",
                4,
                "T",
            ),
        }

        with mock.patch.object(
            typing_core.assembly_graph,
            "Node",
            FakeNode,
        ):

            with self.assertRaises(
                AssertionError
            ):

                helper(
                    "A",
                    allele_nodes={},
                    allele_vars={
                        "A": [
                            "v1",
                        ],
                    },
                    gene_vars=gene_vars,
                    mpileup={},
                    ref_seq="ACGT",
                    simulation=False,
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
                    == "create_allele_node"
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
                == "create_allele_node"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_three_calls(self):

        self.assertEqual(
            len(
                self.typing_calls()
            ),
            3,
        )


    def test_typing_preserves_historical_positional_argument(self):

        calls = self.typing_calls()

        expected = [
            [
                "allele_name",
            ],
            [
                "display_allele",
            ],
            [
                "allele_name",
            ],
        ]

        observed = [
            [
                arg.id
                if isinstance(
                    arg,
                    ast.Name,
                )
                else None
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

        expected_names = [
            "allele_nodes",
            "allele_vars",
            "gene_vars",
            "mpileup",
            "ref_seq",
            "simulation",
        ]

        for call in calls:

            self.assertEqual(
                [
                    keyword.arg
                    for keyword in call.keywords
                ],
                expected_names,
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
                expected_names,
            )


if __name__ == "__main__":
    unittest.main()
