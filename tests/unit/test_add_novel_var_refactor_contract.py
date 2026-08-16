import ast
import inspect
import unittest

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class AddNovelVarRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "add_novel_var",
            ),
            "add_novel_var must be exposed at module level",
        )

        return typing_core.add_novel_var


    def test_helper_is_module_level(self):
        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_is_preserved(self):
        helper = self.helper()

        signature = inspect.signature(
            helper
        )

        self.assertEqual(
            list(signature.parameters),
            [
                "gene_vars",
                "gene_var_list",
                "novel_var_count",
                "var_type",
                "var_pos",
                "var_data",
            ],
        )


    def test_empty_collection_creates_expected_variant(self):
        helper = self.helper()

        gene_vars = {}
        gene_var_list = []

        result = helper(
            gene_vars,
            gene_var_list,
            7,
            "single",
            100,
            "A",
        )

        self.assertEqual(
            result,
            ("nv7", 8),
        )

        self.assertEqual(
            gene_vars,
            {
                "nv7": [
                    "single",
                    100,
                    "A",
                ],
            },
        )

        self.assertEqual(
            gene_var_list,
            [
                [100, "nv7"],
            ],
        )


    def test_variant_is_inserted_between_positions(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                10,
                "A",
            ],
            "v2": [
                "single",
                30,
                "G",
            ],
        }

        gene_var_list = [
            [10, "v1"],
            [30, "v2"],
        ]

        result = helper(
            gene_vars,
            gene_var_list,
            0,
            "single",
            20,
            "C",
        )

        self.assertEqual(
            result,
            ("nv0", 1),
        )

        self.assertEqual(
            gene_var_list,
            [
                [10, "v1"],
                [20, "nv0"],
                [30, "v2"],
            ],
        )

        self.assertEqual(
            gene_vars["nv0"],
            [
                "single",
                20,
                "C",
            ],
        )


    def test_insertion_precedes_other_type_at_same_position(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                20,
                "G",
            ],
        }

        gene_var_list = [
            [20, "v1"],
        ]

        helper(
            gene_vars,
            gene_var_list,
            0,
            "insertion",
            20,
            "AC",
        )

        self.assertEqual(
            gene_var_list,
            [
                [20, "nv0"],
                [20, "v1"],
            ],
        )


    def test_single_precedes_deletion_at_same_position(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "deletion",
                20,
                "3",
            ],
        }

        gene_var_list = [
            [20, "v1"],
        ]

        helper(
            gene_vars,
            gene_var_list,
            0,
            "single",
            20,
            "A",
        )

        self.assertEqual(
            gene_var_list,
            [
                [20, "nv0"],
                [20, "v1"],
            ],
        )


    def test_same_type_is_ordered_by_variant_data(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                20,
                "C",
            ],
            "v2": [
                "single",
                20,
                "T",
            ],
        }

        gene_var_list = [
            [20, "v1"],
            [20, "v2"],
        ]

        helper(
            gene_vars,
            gene_var_list,
            0,
            "single",
            20,
            "G",
        )

        self.assertEqual(
            gene_var_list,
            [
                [20, "v1"],
                [20, "nv0"],
                [20, "v2"],
            ],
        )


    def test_identical_variant_is_rejected_before_mutation(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                20,
                "A",
            ],
        }

        gene_var_list = [
            [20, "v1"],
        ]

        before_vars = {
            key: list(value)
            for key, value
            in gene_vars.items()
        }

        before_list = [
            list(value)
            for value
            in gene_var_list
        ]

        with self.assertRaises(
            AssertionError
        ):
            helper(
                gene_vars,
                gene_var_list,
                0,
                "single",
                20,
                "A",
            )

        self.assertEqual(
            gene_vars,
            before_vars,
        )

        self.assertEqual(
            gene_var_list,
            before_list,
        )


    def test_existing_novel_identifier_is_rejected_before_mutation(self):
        helper = self.helper()

        gene_vars = {
            "nv4": [
                "single",
                5,
                "T",
            ],
        }

        gene_var_list = [
            [5, "nv4"],
        ]

        before_vars = {
            key: list(value)
            for key, value
            in gene_vars.items()
        }

        before_list = [
            list(value)
            for value
            in gene_var_list
        ]

        with self.assertRaises(
            AssertionError
        ):
            helper(
                gene_vars,
                gene_var_list,
                4,
                "single",
                20,
                "A",
            )

        self.assertEqual(
            gene_vars,
            before_vars,
        )

        self.assertEqual(
            gene_var_list,
            before_list,
        )


    def test_existing_variants_remain_unchanged(self):
        helper = self.helper()

        gene_vars = {
            "v1": [
                "single",
                10,
                "A",
            ],
            "v2": [
                "deletion",
                30,
                "2",
            ],
        }

        gene_var_list = [
            [10, "v1"],
            [30, "v2"],
        ]

        original_v1 = list(
            gene_vars["v1"]
        )

        original_v2 = list(
            gene_vars["v2"]
        )

        helper(
            gene_vars,
            gene_var_list,
            3,
            "single",
            20,
            "C",
        )

        self.assertEqual(
            gene_vars["v1"],
            original_v1,
        )

        self.assertEqual(
            gene_vars["v2"],
            original_v2,
        )

        self.assertEqual(
            gene_vars["nv3"],
            [
                "single",
                20,
                "C",
            ],
        )


    def test_typing_no_longer_defines_nested_copy(self):
        source = inspect.getsource(
            typing_core.typing
        )

        tree = ast.parse(
            source
        )

        nested = [
            node
            for node in ast.walk(tree)
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name
            == "add_novel_var"
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_typing_keeps_exactly_one_call(self):
        source = inspect.getsource(
            typing_core.typing
        )

        tree = ast.parse(
            source
        )

        calls = [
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
                == "add_novel_var"
            )
        ]

        self.assertEqual(
            len(calls),
            1,
        )


if __name__ == "__main__":
    unittest.main()
