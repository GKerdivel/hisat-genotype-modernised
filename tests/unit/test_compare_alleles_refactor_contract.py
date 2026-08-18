import ast
import inspect
import io
import unittest
from unittest import mock

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class CompareAllelesRefactorContractTests(unittest.TestCase):

    def helper(self):

        self.assertTrue(
            hasattr(
                typing_core,
                "compare_alleles",
            ),
            "compare_alleles must be exposed at module level",
        )

        return typing_core.compare_alleles


    # ========================================================
    # Structure et signature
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
                "vars1",
                "vars2",
                "print_output",
                "gene_vars",
                "mpileup",
                "msg_out",
                "ref_exons",
                "ref_seq",
            ],
        )

        for parameter in parameters[:3]:

            self.assertEqual(
                parameter.kind,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )

        self.assertIs(
            parameters[0].default,
            inspect.Parameter.empty,
        )

        self.assertIs(
            parameters[1].default,
            inspect.Parameter.empty,
        )

        self.assertIs(
            parameters[2].default,
            True,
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
    # Comportement scientifique
    # ========================================================

    def test_empty_variant_lists_return_reference_state(self):

        helper = self.helper()

        result = helper(
            [],
            [],
            False,
            gene_vars={},
            mpileup={},
            msg_out=[],
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        self.assertEqual(
            result,
            (
                "ACGT",
                [
                    [0, 3],
                ],
                0,
            ),
        )


    def test_matching_single_variant_is_projected(self):

        helper = self.helper()

        result = helper(
            ["v1"],
            ["v1"],
            False,
            gene_vars={
                "v1": (
                    "single",
                    1,
                    "T",
                ),
            },
            mpileup={},
            msg_out=[],
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        self.assertEqual(
            result,
            (
                "ATGT",
                [
                    [0, 3],
                ],
                0,
            ),
        )


    def test_matching_deletion_updates_sequence_and_exons(self):

        helper = self.helper()

        result = helper(
            ["vdel"],
            ["vdel"],
            False,
            gene_vars={
                "vdel": (
                    "deletion",
                    1,
                    "2",
                ),
            },
            mpileup={},
            msg_out=[],
            ref_exons=[
                [0, 4],
            ],
            ref_seq="ABCDE",
        )

        self.assertEqual(
            result,
            (
                "ADE",
                [
                    [0, 2],
                ],
                0,
            ),
        )


    def test_matching_insertion_preserves_historical_noop_projection(self):

        helper = self.helper()

        result = helper(
            ["vins"],
            ["vins"],
            False,
            gene_vars={
                "vins": (
                    "insertion",
                    2,
                    "GG",
                ),
            },
            mpileup={},
            msg_out=[],
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        self.assertEqual(
            result,
            (
                "ACGT",
                [
                    [0, 3],
                ],
                0,
            ),
        )


    def test_unknown_matching_variant_type_preserves_assertion(self):

        helper = self.helper()

        with self.assertRaises(
            AssertionError
        ):

            helper(
                ["vx"],
                ["vx"],
                False,
                gene_vars={
                    "vx": (
                        "unexpected",
                        1,
                        "X",
                    ),
                },
                mpileup={},
                msg_out=[],
                ref_exons=[
                    [0, 3],
                ],
                ref_seq="ACGT",
            )


    def test_node_variant_before_comparison_variant_counts_mismatch(self):

        helper = self.helper()

        result = helper(
            ["cmp"],
            ["node"],
            False,
            gene_vars={
                "cmp": (
                    "single",
                    2,
                    "G",
                ),
                "node": (
                    "single",
                    1,
                    "T",
                ),
            },
            mpileup={},
            msg_out=[],
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        self.assertEqual(
            result[2],
            1,
        )


    def test_print_output_false_does_not_require_diagnostic_objects(self):

        helper = self.helper()

        result = helper(
            ["v1"],
            ["v1"],
            False,
            gene_vars={
                "v1": (
                    "single",
                    1,
                    "T",
                ),
            },
            mpileup={},
            msg_out=None,
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        self.assertEqual(
            result[0],
            "ATGT",
        )

        self.assertEqual(
            result[2],
            0,
        )


    def test_print_output_true_writes_matching_variant_to_msg_out(self):

        helper = self.helper()

        buffer = io.StringIO()

        result = helper(
            ["v1"],
            ["v1"],
            True,
            gene_vars={
                "v1": (
                    "single",
                    1,
                    "T",
                ),
            },
            mpileup={
                1: "PILEUP",
            },
            msg_out=[
                buffer,
            ],
            ref_exons=[
                [0, 3],
            ],
            ref_seq="ACGT",
        )

        output = buffer.getvalue()

        self.assertIn(
            "v1",
            output,
        )

        self.assertIn(
            "PILEUP",
            output,
        )

        self.assertEqual(
            result,
            (
                "ATGT",
                [
                    [0, 3],
                ],
                0,
            ),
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
                    == "compare_alleles"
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
                == "compare_alleles"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_two_calls(self):

        self.assertEqual(
            len(
                self.typing_calls()
            ),
            2,
        )


    def test_typing_preserves_historical_positional_arguments(self):

        calls = self.typing_calls()

        expected = [
            [
                "cmp_vars",
                "node_vars",
            ],
            [
                "cmp_vars",
                "node_vars",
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


    def test_typing_preserves_historical_print_output_usage(self):

        calls = self.typing_calls()

        first_print_keywords = [
            keyword
            for keyword in calls[0].keywords
            if keyword.arg == "print_output"
        ]

        second_print_keywords = [
            keyword
            for keyword in calls[1].keywords
            if keyword.arg == "print_output"
        ]

        self.assertEqual(
            first_print_keywords,
            [],
        )

        self.assertEqual(
            len(second_print_keywords),
            1,
        )

        value = second_print_keywords[0].value

        self.assertIsInstance(
            value,
            ast.Constant,
        )

        self.assertIs(
            value.value,
            False,
        )


    def test_typing_passes_closure_state_as_keywords(self):

        calls = self.typing_calls()

        expected = [
            "gene_vars",
            "mpileup",
            "msg_out",
            "ref_exons",
            "ref_seq",
        ]

        for call in calls:

            closure_keywords = [
                keyword
                for keyword in call.keywords
                if keyword.arg != "print_output"
            ]

            self.assertEqual(
                [
                    keyword.arg
                    for keyword in closure_keywords
                ],
                expected,
            )

            self.assertEqual(
                [
                    keyword.value.id
                    if isinstance(
                        keyword.value,
                        ast.Name,
                    )
                    else None
                    for keyword in closure_keywords
                ],
                expected,
            )


if __name__ == "__main__":
    unittest.main()
