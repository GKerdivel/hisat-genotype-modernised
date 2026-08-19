import ast
import hashlib
import inspect
import textwrap
import unittest

from hisatgenotype_modules import hisatgenotype_typing_process as typing_process


SPEC = {'body_sha256': 'c8cbcd4d2bd1ea1375ef7ea9a3a98f6a44b421fff0920ae9eaad91bc6c91a4ef',
 'call_count': 7,
 'calls': [{'args': ["Constant(value='I')", "Name(id='insertion', ctx=Load())"],
            'index': 1,
            'keywords': [],
            'line': 887,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='D')", "Name(id='deletion', ctx=Load())"],
            'index': 2,
            'keywords': [],
            'line': 890,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='M')", "Name(id='mismatch', ctx=Load())"],
            'index': 3,
            'keywords': [],
            'line': 894,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='D')", "Name(id='deletion', ctx=Load())"],
            'index': 4,
            'keywords': [],
            'line': 897,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='I')", "Name(id='insertion', ctx=Load())"],
            'index': 5,
            'keywords': [],
            'line': 905,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='I')", "Name(id='insertion', ctx=Load())"],
            'index': 6,
            'keywords': [],
            'line': 916,
            'parent_type': 'Expr'},
           {'args': ["Constant(value='D')", "Name(id='deletion', ctx=Load())"],
            'index': 7,
            'keywords': [],
            'line': 918,
            'parent_type': 'Expr'}],
 'closure': ['Vars', 'backbone_freq', 'cmp_name', 'min_var_freq'],
 'control_shape': {'Assert': 5, 'For': 2, 'If': 6},
 'expected_pre_refactor_failures': 7,
 'globals': [],
 'helper': 'insertVar',
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['type', 'info'],
               'posonly': [],
               'vararg': None},
 'test_count': 11}


def ast_dump(node):
    return ast.dump(
        node,
        include_attributes=False,
    )


class ExtractVarsNestedHelperRefactorContractTests(unittest.TestCase):

    def module_helper(self):

        self.assertTrue(
            hasattr(
                typing_process,
                SPEC["helper"],
            ),
            (
                SPEC["helper"]
                + " must be exposed at module level"
            ),
        )

        return getattr(
            typing_process,
            SPEC["helper"],
        )


    def module_helper_node(self):

        helper = self.module_helper()

        source = textwrap.dedent(
            inspect.getsource(
                helper
            )
        )

        tree = ast.parse(
            source
        )

        matches = [
            node
            for node in tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == SPEC["helper"]
            )
        ]

        self.assertEqual(
            len(matches),
            1,
        )

        return matches[0]


    def extract_tree(self):

        source = textwrap.dedent(
            inspect.getsource(
                typing_process.extract_vars
            )
        )

        return ast.parse(
            source
        )


    def extract_calls(self):

        tree = self.extract_tree()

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
                    and node.func.id == SPEC["helper"]
                )
            ],
            key=lambda node: (
                node.lineno,
                node.col_offset,
            ),
        )

        return tree, calls


    # ========================================================
    # Module-level extraction
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.module_helper()

        self.assertEqual(
            helper.__module__,
            typing_process.__name__,
        )


    def test_helper_body_ast_fingerprint_is_preserved(self):

        node = self.module_helper_node()

        body_dump = "\n".join(
            ast_dump(
                statement
            )
            for statement in node.body
        )

        observed = hashlib.sha256(
            body_dump.encode(
                "utf-8"
            )
        ).hexdigest()

        self.assertEqual(
            observed,
            SPEC["body_sha256"],
        )


    def test_helper_signature_preserves_historical_parameters(self):

        node = self.module_helper_node()

        historical = SPEC[
            "signature"
        ]

        self.assertEqual(
            [
                arg.arg
                for arg in node.args.posonlyargs
            ],
            historical["posonly"],
        )

        self.assertEqual(
            [
                arg.arg
                for arg in node.args.args
            ],
            historical["positional"],
        )

        self.assertEqual(
            (
                node.args.vararg.arg
                if node.args.vararg is not None
                else None
            ),
            historical["vararg"],
        )

        self.assertEqual(
            (
                node.args.kwarg.arg
                if node.args.kwarg is not None
                else None
            ),
            historical["kwarg"],
        )

        self.assertEqual(
            [
                ast_dump(
                    value
                )
                for value in node.args.defaults
            ],
            historical["defaults"],
        )

        expected_kwonly = (
            historical["kwonly"]
            + SPEC["closure"]
        )

        self.assertEqual(
            [
                arg.arg
                for arg in node.args.kwonlyargs
            ],
            expected_kwonly,
        )

        observed_kw_defaults = [
            (
                None
                if value is None
                else ast_dump(
                    value
                )
            )
            for value in node.args.kw_defaults
        ]

        expected_kw_defaults = (
            historical["kw_defaults"]
            + [
                None
                for _ in SPEC["closure"]
            ]
        )

        self.assertEqual(
            observed_kw_defaults,
            expected_kw_defaults,
        )


    def test_helper_control_flow_shape_is_preserved(self):

        node = self.module_helper_node()

        interesting = (
            ast.If,
            ast.IfExp,
            ast.For,
            ast.AsyncFor,
            ast.While,
            ast.Try,
            ast.With,
            ast.AsyncWith,
            ast.Break,
            ast.Continue,
            ast.Return,
            ast.Raise,
            ast.Assert,
        )

        observed = {}

        for child in ast.walk(
            node
        ):

            if isinstance(
                child,
                interesting,
            ):

                name = type(
                    child
                ).__name__

                observed[name] = (
                    observed.get(
                        name,
                        0,
                    )
                    + 1
                )

        self.assertEqual(
            observed,
            SPEC["control_shape"],
        )


    def test_module_global_dependencies_are_preserved(self):

        node = self.module_helper_node()

        loaded = {
            child.id
            for child in ast.walk(
                node
            )
            if (
                isinstance(
                    child,
                    ast.Name,
                )
                and isinstance(
                    child.ctx,
                    ast.Load,
                )
            )
        }

        for name in SPEC["globals"]:

            self.assertIn(
                name,
                loaded,
            )


    # ========================================================
    # extract_vars()
    # ========================================================

    def test_extract_vars_no_longer_defines_nested_helper(self):

        tree = self.extract_tree()

        nested = [
            node.name
            for node in ast.walk(
                tree
            )
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == SPEC["helper"]
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_extract_vars_keeps_historical_call_count(self):

        _, calls = self.extract_calls()

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_extract_vars_preserves_historical_positional_arguments(self):

        _, calls = self.extract_calls()

        observed = [
            [
                ast_dump(
                    arg
                )
                for arg in call.args
            ]
            for call in calls
        ]

        expected = [
            call["args"]
            for call in SPEC["calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_extract_vars_preserves_historical_keywords(self):

        _, calls = self.extract_calls()

        closure = set(
            SPEC["closure"]
        )

        observed = []

        for call in calls:

            historical_keywords = []

            for keyword in call.keywords:

                if keyword.arg in closure:
                    continue

                historical_keywords.append(
                    [
                        keyword.arg,
                        ast_dump(
                            keyword.value
                        ),
                    ]
                )

            observed.append(
                historical_keywords
            )

        expected = [
            call["keywords"]
            for call in SPEC["calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_extract_vars_passes_closure_state_as_keywords(self):

        _, calls = self.extract_calls()

        expected = SPEC[
            "closure"
        ]

        for call in calls:

            closure_keywords = [
                keyword
                for keyword in call.keywords
                if keyword.arg in set(
                    expected
                )
            ]

            self.assertEqual(
                [
                    keyword.arg
                    for keyword in closure_keywords
                ],
                expected,
            )

            for keyword, expected_name in zip(
                closure_keywords,
                expected,
            ):

                self.assertIsInstance(
                    keyword.value,
                    ast.Name,
                )

                self.assertEqual(
                    keyword.value.id,
                    expected_name,
                )


    def test_extract_vars_preserves_historical_call_parent_types(self):

        tree, calls = self.extract_calls()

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

        observed = [
            type(
                parents[
                    id(call)
                ]
            ).__name__
            for call in calls
        ]

        expected = [
            call["parent_type"]
            for call in SPEC["calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


if __name__ == "__main__":
    unittest.main()
