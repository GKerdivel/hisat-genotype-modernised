import ast
import builtins
import hashlib
from pathlib import Path
import unittest

from hisatgenotype_modules import hisatgenotype_assembly_graph as assembly_graph


SPEC = {'body_sha256': '647399ce12a44f42fdd190479c8b1a1a3d92695a0a4bfafa82f94d11583a94cf',
 'call_count': 3,
 'calls': [{'args': ["Name(id='num_ids', ctx=Load())"],
            'index': 1,
            'keywords': [],
            'line': 1145,
            'parent_type': 'BinOp'},
           {'args': ["Name(id='num_ids', ctx=Load())"],
            'index': 2,
            'keywords': [],
            'line': 1162,
            'parent_type': 'BinOp'},
           {'args': ["Subscript(value=Subscript(value=Name(id='classes', ctx=Load()), "
                     "slice=Name(id='c', ctx=Load()), ctx=Load()), slice=Constant(value=1), "
                     'ctx=Load())'],
            'index': 3,
            'keywords': [],
            'line': 1525,
            'parent_type': 'BinOp'}],
 'class': 'Graph',
 'closure': ['id_to_num', 'num_to_id'],
 'closure_keyword_order': ['id_to_num', 'num_to_id'],
 'control_shape': {'For': 1, 'If': 1, 'Return': 1},
 'expected_pre_refactor_failures': 7,
 'expected_pre_refactor_passes': 5,
 'globals': ['get_mate_node_id'],
 'helper': 'get_mate_num_ids',
 'historical_signature': {'defaults': [],
                          'kw_defaults': [],
                          'kwarg': None,
                          'kwonly': [],
                          'positional': ['num_ids'],
                          'posonly': [],
                          'vararg': None},
 'incoming_helper_calls': [],
 'location': {'end': 1118, 'lines': 10, 'start': 1109},
 'method': 'guided_DeBruijn',
 'mutated_closures': [],
 'mutated_globals': [],
 'outgoing_helper_calls': [],
 'phase': '7E',
 'risk_score': 39,
 'self': {'method_calls': [], 'reads': [], 'writes': []},
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['num_ids'],
               'posonly': [],
               'vararg': None},
 'step': 'second-helper',
 'target_signature': {'defaults': [],
                      'kw_defaults': [None, None],
                      'kwarg': None,
                      'kwonly': ['id_to_num', 'num_to_id'],
                      'positional': ['num_ids'],
                      'posonly': [],
                      'vararg': None},
 'test_count': 12}


def ast_dump(node):
    return ast.dump(
        node,
        include_attributes=False,
    )


class GetMateNumIdsRefactorContractTests(unittest.TestCase):

    # ========================================================
    # AST module complet
    # ========================================================

    def module_tree(self):

        path = Path(
            assembly_graph.__file__
        )

        source = path.read_text(
            encoding="utf-8"
        )

        tree = ast.parse(
            source,
            filename=str(path),
        )

        return (
            path,
            source,
            tree,
        )


    def graph_and_method(self):

        _, _, tree = self.module_tree()

        graphs = [
            node
            for node in tree.body
            if (
                isinstance(
                    node,
                    ast.ClassDef,
                )
                and node.name == SPEC["class"]
            )
        ]

        self.assertEqual(
            len(graphs),
            1,
        )

        graph = graphs[0]

        methods = [
            node
            for node in graph.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name == SPEC["method"]
            )
        ]

        self.assertEqual(
            len(methods),
            1,
        )

        return (
            tree,
            graph,
            methods[0],
        )


    def module_helper_node(self):

        _, _, tree = self.module_tree()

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
            (
                SPEC["helper"]
                + " must exist exactly once "
                + "at module level"
            ),
        )

        return matches[0]


    def direct_method_calls(self):

        _, _, method = self.graph_and_method()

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
    #
    # Ces tests sont ROUGES avant extraction.
    # ========================================================

    def test_helper_is_module_level(self):

        helper = self.module_helper_node()

        self.assertEqual(
            helper.name,
            SPEC["helper"],
        )


    def test_helper_body_ast_fingerprint_is_preserved(self):

        helper = self.module_helper_node()

        body_dump = "\n".join(
            ast_dump(
                statement
            )
            for statement in helper.body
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


    def test_helper_signature_exposes_closures_as_keyword_only(self):

        helper = self.module_helper_node()

        observed = {
            "posonly": [
                arg.arg
                for arg
                in helper.args.posonlyargs
            ],
            "positional": [
                arg.arg
                for arg
                in helper.args.args
            ],
            "vararg": (
                helper.args.vararg.arg
                if helper.args.vararg
                is not None
                else None
            ),
            "kwonly": [
                arg.arg
                for arg
                in helper.args.kwonlyargs
            ],
            "kwarg": (
                helper.args.kwarg.arg
                if helper.args.kwarg
                is not None
                else None
            ),
            "defaults": [
                ast_dump(
                    value
                )
                for value
                in helper.args.defaults
            ],
            "kw_defaults": [
                (
                    None
                    if value is None
                    else ast_dump(
                        value
                    )
                )
                for value
                in helper.args.kw_defaults
            ],
        }

        self.assertEqual(
            observed,
            SPEC["target_signature"],
        )


    def test_helper_control_flow_shape_is_preserved(self):

        helper = self.module_helper_node()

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

        for node in ast.walk(
            helper
        ):

            if isinstance(
                node,
                interesting,
            ):

                name = type(
                    node
                ).__name__

                observed[
                    name
                ] = (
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


    def test_helper_free_globals_are_preserved(self):

        helper = self.module_helper_node()

        parameters = {
            arg.arg
            for arg in (
                list(
                    helper.args.posonlyargs
                )
                + list(
                    helper.args.args
                )
                + list(
                    helper.args.kwonlyargs
                )
            )
        }

        if helper.args.vararg is not None:
            parameters.add(
                helper.args.vararg.arg
            )

        if helper.args.kwarg is not None:
            parameters.add(
                helper.args.kwarg.arg
            )


        locals_ = set(
            parameters
        )


        for node in ast.walk(
            helper
        ):

            if (
                isinstance(
                    node,
                    ast.Name,
                )
                and isinstance(
                    node.ctx,
                    (
                        ast.Store,
                        ast.Del,
                    ),
                )
            ):

                locals_.add(
                    node.id
                )


        loaded = {
            node.id
            for node in ast.walk(
                helper
            )
            if (
                isinstance(
                    node,
                    ast.Name,
                )
                and isinstance(
                    node.ctx,
                    ast.Load,
                )
            )
        }


        free = sorted(
            loaded
            - locals_
            - set(
                dir(
                    builtins
                )
            )
        )


        self.assertEqual(
            free,
            SPEC["globals"],
        )


    # ========================================================
    # guided_DeBruijn
    # ========================================================

    def test_guided_debruijn_no_longer_defines_nested_helper(self):

        _, _, method = self.graph_and_method()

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


    # ========================================================
    # Invariants historiques des appels
    #
    # Ces 5 tests doivent déjà être VERTS avant extraction.
    # ========================================================

    def test_guided_debruijn_keeps_historical_call_count(self):

        _, _, calls = self.direct_method_calls()

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_guided_debruijn_preserves_call_lines_and_order(self):

        _, _, calls = self.direct_method_calls()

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


    def test_guided_debruijn_preserves_historical_positional_arguments(self):

        _, _, calls = self.direct_method_calls()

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

        _, _, calls = self.direct_method_calls()

        for call, expected in zip(
            calls,
            SPEC["calls"],
        ):

            historical_count = len(
                expected["keywords"]
            )

            observed_historical = [
                [
                    keyword.arg,
                    ast_dump(
                        keyword.value
                    ),
                ]
                for keyword
                in call.keywords[
                    :historical_count
                ]
            ]

            self.assertEqual(
                observed_historical,
                expected["keywords"],
            )


    def test_guided_debruijn_preserves_call_parent_types(self):

        _, parents, calls = self.direct_method_calls()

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


    # ========================================================
    # Nouvelle propagation des closures
    #
    # ROUGE avant extraction.
    # ========================================================

    def test_guided_debruijn_passes_closure_state_as_keywords(self):

        _, _, calls = self.direct_method_calls()

        for call, historical in zip(
            calls,
            SPEC["calls"],
        ):

            historical_count = len(
                historical["keywords"]
            )

            closure_keywords = call.keywords[
                historical_count:
            ]


            self.assertEqual(
                [
                    keyword.arg
                    for keyword
                    in closure_keywords
                ],
                SPEC[
                    "closure_keyword_order"
                ],
            )


            for keyword, expected_name in zip(
                closure_keywords,
                SPEC[
                    "closure_keyword_order"
                ],
            ):

                self.assertIsInstance(
                    keyword.value,
                    ast.Name,
                )

                self.assertEqual(
                    keyword.value.id,
                    expected_name,
                )


if __name__ == "__main__":
    unittest.main()
