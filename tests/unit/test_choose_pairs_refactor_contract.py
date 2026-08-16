import ast
import inspect
import unittest

from hisatgenotype_modules import hisatgenotype_typing_core as typing_core


class ChoosePairsRefactorContractTests(unittest.TestCase):

    def helper(self):
        self.assertTrue(
            hasattr(
                typing_core,
                "choose_pairs",
            ),
            "choose_pairs must be exposed at module level",
        )

        return typing_core.choose_pairs


    def test_helper_is_module_level(self):
        helper = self.helper()

        self.assertEqual(
            helper.__module__,
            typing_core.__name__,
        )


    def test_signature_makes_pair_interdist_explicit(self):
        helper = self.helper()

        signature = inspect.signature(
            helper
        )

        self.assertEqual(
            list(signature.parameters),
            [
                "left_positive_hts",
                "right_positive_hts",
                "pair_interdist",
            ],
        )

        for parameter in signature.parameters.values():
            self.assertIs(
                parameter.default,
                inspect.Parameter.empty,
            )


    def test_empty_side_is_historical_noop(self):
        helper = self.helper()

        left = set()
        right = {
            "40-50",
            "80-90",
        }

        result_left, result_right = helper(
            left,
            right,
            19,
        )

        # Historical branch is not entered:
        # the original objects are returned.
        self.assertIs(
            result_left,
            left,
        )

        self.assertIs(
            result_right,
            right,
        )


    def test_two_singletons_are_historical_noop(self):
        helper = self.helper()

        left = {
            "10-20",
        }

        right = {
            "40-50",
        }

        result_left, result_right = helper(
            left,
            right,
            19,
        )

        # max(len(left), len(right)) < 2
        self.assertIs(
            result_left,
            left,
        )

        self.assertIs(
            result_right,
            right,
        )


    def test_pair_interdist_drives_closest_pair_selection(self):
        helper = self.helper()

        left = {
            "10-20",
            "100-110",
        }

        right = {
            "40-50",
        }

        near_left, near_right = helper(
            left,
            right,
            19,
        )

        self.assertEqual(
            near_left,
            {
                "10-20",
            },
        )

        self.assertEqual(
            near_right,
            {
                "40-50",
            },
        )


        far_left, far_right = helper(
            left,
            right,
            49,
        )

        self.assertEqual(
            far_left,
            {
                "100-110",
            },
        )

        self.assertEqual(
            far_right,
            {
                "40-50",
            },
        )


    def test_equal_distance_pairs_are_all_preserved(self):
        helper = self.helper()

        left = {
            "10-20",
            "60-70",
        }

        right = {
            "40-50",
        }

        result_left, result_right = helper(
            left,
            right,
            14,
        )

        # Historical distances:
        #
        # 10-20 / 40-50 -> 19
        # 60-70 / 40-50 -> 9
        #
        # Both are 5 away from expected 14.
        self.assertEqual(
            result_left,
            {
                "10-20",
                "60-70",
            },
        )

        self.assertEqual(
            result_right,
            {
                "40-50",
            },
        )


    def test_filtering_does_not_mutate_input_sets(self):
        helper = self.helper()

        left = {
            "10-20",
            "100-110",
        }

        right = {
            "40-50",
        }

        original_left = set(
            left
        )

        original_right = set(
            right
        )

        result_left, result_right = helper(
            left,
            right,
            19,
        )

        self.assertEqual(
            left,
            original_left,
        )

        self.assertEqual(
            right,
            original_right,
        )

        # In the filtering branch the historical
        # helper rebinds both locals to new sets.
        self.assertIsNot(
            result_left,
            left,
        )

        self.assertIsNot(
            result_right,
            right,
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
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == "choose_pairs"
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def typing_choose_pairs_calls(self):
        source = inspect.getsource(
            typing_core.typing
        )

        tree = ast.parse(
            source
        )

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
                == "choose_pairs"
            )
        ]


    def test_typing_keeps_exactly_one_call(self):
        calls = self.typing_choose_pairs_calls()

        self.assertEqual(
            len(calls),
            1,
        )


    def test_typing_passes_pair_interdist_explicitly(self):
        calls = self.typing_choose_pairs_calls()

        self.assertEqual(
            len(calls),
            1,
        )

        call = calls[0]

        self.assertEqual(
            len(call.args),
            3,
        )

        self.assertEqual(
            [
                arg.id
                if isinstance(
                    arg,
                    ast.Name,
                )
                else None
                for arg in call.args
            ],
            [
                "left_positive_hts",
                "right_positive_hts",
                "pair_interdist",
            ],
        )

        self.assertEqual(
            call.keywords,
            [],
        )


if __name__ == "__main__":
    unittest.main()
