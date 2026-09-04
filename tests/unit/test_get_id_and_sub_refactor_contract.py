import ast
import hashlib
import inspect
import textwrap
import unittest

from hisatgenotype_modules import hisatgenotype_assembly_graph as assembly_graph


SPEC = {'body_sha256': 'f769014b959a0d35a3c030e5010426c2c5d45523cbb30aafb1e3fad2169bf91f',
 'call_count': 8,
 'calls': [{'args': ["Subscript(value=Name(id='num_to_id', ctx=Load()), slice=Name(id='num_id', "
                     'ctx=Load()), ctx=Load())'],
            'index': 1,
            'keywords': [],
            'line': 843,
            'parent_type': 'Subscript'},
           {'args': ["Subscript(value=Name(id='num_to_id', ctx=Load()), slice=Name(id='num_id', "
                     'ctx=Load()), ctx=Load())'],
            'index': 2,
            'keywords': [],
            'line': 853,
            'parent_type': 'Subscript'},
           {'args': ["Subscript(value=Name(id='num_to_id', ctx=Load()), slice=Name(id='num_id', "
                     'ctx=Load()), ctx=Load())'],
            'index': 3,
            'keywords': [],
            'line': 856,
            'parent_type': 'Subscript'},
           {'args': ["Subscript(value=Name(id='num_to_id', ctx=Load()), slice=Name(id='num_id', "
                     'ctx=Load()), ctx=Load())'],
            'index': 4,
            'keywords': [],
            'line': 885,
            'parent_type': 'Subscript'},
           {'args': ["Name(id='id_sub', ctx=Load())"],
            'index': 5,
            'keywords': [],
            'line': 900,
            'parent_type': 'Assign'},
           {'args': ["Name(id='id_sub2', ctx=Load())"],
            'index': 6,
            'keywords': [],
            'line': 911,
            'parent_type': 'Assign'},
           {'args': ["Name(id='id_sub', ctx=Load())"],
            'index': 7,
            'keywords': [],
            'line': 956,
            'parent_type': 'Assign'},
           {'args': ["Name(id='id_sub', ctx=Load())"],
            'index': 8,
            'keywords': [],
            'line': 1038,
            'parent_type': 'Subscript'}],
 'class': 'Graph',
 'closure': [],
 'control_shape': {'Return': 1},
 'expected_pre_refactor_failures': 6,
 'globals': [],
 'helper': 'get_id_and_sub',
 'incoming_helper_calls': [],
 'location': {'end': 731, 'lines': 3, 'start': 729},
 'method': 'guided_DeBruijn',
 'mutated_closures': [],
 'mutated_globals': [],
 'outgoing_helper_calls': [],
 'risk_score': 19,
 'self': {'method_calls': [], 'reads': [], 'writes': []},
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['id'],
               'posonly': [],
               'vararg': None},
 'test_count': 11}


def ast_dump(node):
    return ast.dump(
        node,
        include_attributes=False,
    )


class GetIdAndSubRefactorContractTests(unittest.TestCase):

    # ========================================================
    # Helpers AST
    # ========================================================

    def module_helper(self):

        self.assertTrue(
            hasattr(
                assembly_graph,
                SPEC["helper"],
            ),
            (
                SPEC["helper"]
                + " must be exposed at module level"
            ),
        )

        return getattr(
            assembly_graph,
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


    def guided_method_tree(self):

        source = textwrap.dedent(
            inspect.getsource(
                assembly_graph.Graph.guided_DeBruijn
            )
        )

        return ast.parse(
            source
        )


    def guided_method_node(self):

        tree = self.guided_method_tree()

        matches = [
            node
            for node in tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == SPEC["method"]
            )
        ]

        self.assertEqual(
            len(matches),
            1,
        )

        return matches[0]


    def guided_calls(self):

        method = self.guided_method_node()

        parents = {}

        for parent in ast.walk(
            method
        ):

            for child in ast.iter_child_nodes(
                parent
            ):

                parents[
                    id(child)
                ] = parent


        def owner(node):

            current = node

            while id(current) in parents:

                current = parents[
                    id(current)
                ]

                if isinstance(
                    current,
                    ast.FunctionDef,
                ):
                    return current

            return None


        calls = [
            node
            for node in ast.walk(
                method
            )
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
                and owner(node) is method
            )
        ]


        calls.sort(
            key=lambda node: (
                node.lineno,
                node.col_offset,
                node.end_lineno,
                node.end_col_offset,
            )
        )


        return (
            method,
            parents,
            calls,
        )


    # ========================================================
    # Nouveau helper module-level
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.module_helper()

        self.assertEqual(
            helper.__module__,
            assembly_graph.__name__,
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

        observed = {
            "posonly": [
                arg.arg
                for arg in node.args.posonlyargs
            ],
            "positional": [
                arg.arg
                for arg in node.args.args
            ],
            "vararg": (
                node.args.vararg.arg
                if node.args.vararg is not None
                else None
            ),
            "kwonly": [
                arg.arg
                for arg in node.args.kwonlyargs
            ],
            "kwarg": (
                node.args.kwarg.arg
                if node.args.kwarg is not None
                else None
            ),
            "defaults": [
                ast_dump(
                    value
                )
                for value in node.args.defaults
            ],
            "kw_defaults": [
                (
                    None
                    if value is None
                    else ast_dump(
                        value
                    )
                )
                for value in node.args.kw_defaults
            ],
        }

        self.assertEqual(
            observed,
            historical,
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


    def test_helper_global_dependencies_are_preserved(self):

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

        self.assertEqual(
            SPEC["globals"],
            [],
        )

        self.assertEqual(
            SPEC["closure"],
            [],
        )


    # ========================================================
    # guided_DeBruijn()
    # ========================================================

    def test_guided_debruijn_no_longer_defines_nested_helper(self):

        method = self.guided_method_node()

        nested = [
            node.name
            for node in ast.walk(
                method
            )
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node is not method
                and node.name == SPEC["helper"]
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_guided_debruijn_keeps_historical_call_count(self):

        _, _, calls = self.guided_calls()

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_guided_debruijn_preserves_call_lines_and_order(self):

        _, _, calls = self.guided_calls()

        observed = [
            call.lineno
            for call in calls
        ]

        self.assertEqual(
            len(observed),
            SPEC["call_count"],
        )

        self.assertTrue(
            all(
                left < right
                for left, right in zip(
                    observed,
                    observed[1:],
                )
            ),
            (
                "helper calls must retain "
                "their source order"
            ),
        )


    def test_guided_debruijn_preserves_historical_arguments(self):

        _, _, calls = self.guided_calls()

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


    def test_guided_debruijn_preserves_historical_keywords(self):

        _, _, calls = self.guided_calls()

        observed = [
            [
                [
                    keyword.arg,
                    ast_dump(
                        keyword.value
                    ),
                ]
                for keyword in call.keywords
            ]
            for call in calls
        ]

        expected = [
            call["keywords"]
            for call in SPEC["calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_guided_debruijn_preserves_call_parent_types(self):

        _, parents, calls = self.guided_calls()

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
