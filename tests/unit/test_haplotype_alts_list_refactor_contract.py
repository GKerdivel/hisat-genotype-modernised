import ast
import inspect
import unittest

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class HaplotypeAltsListRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "haplotype_alts_list",
            ),
            "haplotype_alts_list must be exposed at module level",
        )

        return typing_core.haplotype_alts_list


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
                "haplotype_alts",
                "left",
            ],
        )

        self.assertIs(
            signature.parameters[
                "left"
            ].default,
            True,
        )


    def test_left_sort_uses_last_haplotype_coordinate(self):
        helper = self.helper()

        haplotypes = {
            "5-20": object(),
            "2-30": object(),
            "9-10": object(),
        }

        result = helper(
            haplotypes,
            True,
        )

        self.assertEqual(
            result,
            [
                [10, "9-10"],
                [20, "5-20"],
                [30, "2-30"],
            ],
        )


    def test_default_direction_is_left(self):
        helper = self.helper()

        haplotypes = {
            "5-20": None,
            "2-30": None,
            "9-10": None,
        }

        self.assertEqual(
            helper(haplotypes),
            [
                [10, "9-10"],
                [20, "5-20"],
                [30, "2-30"],
            ],
        )


    def test_right_sort_uses_first_haplotype_coordinate(self):
        helper = self.helper()

        haplotypes = {
            "5-20": None,
            "2-30": None,
            "9-10": None,
        }

        result = helper(
            haplotypes,
            False,
        )

        self.assertEqual(
            result,
            [
                [2, "2-30"],
                [5, "5-20"],
                [9, "9-10"],
            ],
        )


    def test_input_mapping_is_not_modified(self):
        helper = self.helper()

        haplotypes = {
            "5-20": "a",
            "2-30": "b",
        }

        before = dict(
            haplotypes
        )

        helper(
            haplotypes,
            True,
        )

        self.assertEqual(
            haplotypes,
            before,
        )


    def test_typing_no_longer_defines_nested_copy(self):
        source = inspect.getsource(
            typing_core.typing
        )

        tree = ast.parse(
            source
        )

        nested_names = {
            node.name
            for node in ast.walk(tree)
            if isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name
            == "haplotype_alts_list"
        }

        self.assertEqual(
            nested_names,
            set(),
        )


    def test_typing_keeps_exactly_two_calls(self):
        source = inspect.getsource(
            typing_core.typing
        )

        tree = ast.parse(
            source
        )

        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(
                node,
                ast.Call,
            )
            and isinstance(
                node.func,
                ast.Name,
            )
            and node.func.id
            == "haplotype_alts_list"
        ]

        self.assertEqual(
            len(calls),
            2,
        )


if __name__ == "__main__":
    unittest.main()
