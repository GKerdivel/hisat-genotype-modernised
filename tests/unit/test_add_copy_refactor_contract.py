import ast
import builtins
import hashlib
from pathlib import Path
import unittest

from hisatgenotype_modules import hisatgenotype_assembly_graph as assembly_graph


SPEC = {'body_sha256': '236dbfe42370245742344da7fe9ac382acf26923b97a30acdee4caef5ef1b983',
 'call_count': 2,
 'calls': [{'args': ["Name(id='classes', ctx=Load())",
                     "Name(id='classes2', ctx=Load())",
                     'Constant(value=1)',
                     'Constant(value=1)',
                     'Constant(value=1)'],
            'historical_line': 1490,
            'index': 1,
            'keywords': [],
            'parent_type': 'Expr'},
           {'args': ["Name(id='classes', ctx=Load())",
                     "Name(id='classes2', ctx=Load())",
                     'Constant(value=0)',
                     'Constant(value=0)',
                     'Constant(value=0)'],
            'historical_line': 1493,
            'index': 2,
            'keywords': [],
            'parent_type': 'Expr'}],
 'class': 'Graph',
 'closure': ['best_i', 'best_i2', 'copy_list', 'known_alleles', 'num_to_id'],
 'closure_parameters': ['best_i', 'best_i2', 'copy_list', 'known_alleles', 'num_to_id'],
 'control_shape': {'If': 1},
 'expected_pre_refactor_failures': 7,
 'expected_pre_refactor_passes': 5,
 'globals': [],
 'helper': 'add_copy',
 'historical_definition': {'immediate_parent': 'While', 'lexical_owner': 'guided_DeBruijn'},
 'historical_signature': {'defaults': [],
                          'kw_defaults': [],
                          'kwarg': None,
                          'kwonly': [],
                          'positional': ['classes', 'classes2', 'i', 'j', 'k'],
                          'posonly': [],
                          'vararg': None},
 'incoming_helper_calls': [],
 'location': {'end': 1464, 'lines': 14, 'start': 1451},
 'method': 'guided_DeBruijn',
 'mutated_closures': ['copy_list'],
 'mutated_globals': [],
 'mutation_contract': {'copy_list': {'binding_reassignments': 0,
                                     'method_calls': ['append'],
                                     'mode': 'in-place'}},
 'ordinal': 'sixth-helper',
 'outgoing_helper_calls': [],
 'phase': '7E',
 'risk_score': 76,
 'self': {'method_calls': [], 'reads': [], 'writes': []},
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['classes', 'classes2', 'i', 'j', 'k'],
               'posonly': [],
               'vararg': None},
 'step': '7E27',
 'target_calls': [{'args': ["Name(id='classes', ctx=Load())",
                            "Name(id='classes2', ctx=Load())",
                            'Constant(value=1)',
                            'Constant(value=1)',
                            'Constant(value=1)'],
                   'closure_keywords': [['best_i', "Name(id='best_i', ctx=Load())"],
                                        ['best_i2', "Name(id='best_i2', ctx=Load())"],
                                        ['copy_list', "Name(id='copy_list', ctx=Load())"],
                                        ['known_alleles', "Name(id='known_alleles', ctx=Load())"],
                                        ['num_to_id', "Name(id='num_to_id', ctx=Load())"]],
                   'historical_keywords': [],
                   'historical_line': 1490,
                   'index': 1,
                   'parent_type': 'Expr',
                   'target_keywords': [['best_i', "Name(id='best_i', ctx=Load())"],
                                       ['best_i2', "Name(id='best_i2', ctx=Load())"],
                                       ['copy_list', "Name(id='copy_list', ctx=Load())"],
                                       ['known_alleles', "Name(id='known_alleles', ctx=Load())"],
                                       ['num_to_id', "Name(id='num_to_id', ctx=Load())"]]},
                  {'args': ["Name(id='classes', ctx=Load())",
                            "Name(id='classes2', ctx=Load())",
                            'Constant(value=0)',
                            'Constant(value=0)',
                            'Constant(value=0)'],
                   'closure_keywords': [['best_i', "Name(id='best_i', ctx=Load())"],
                                        ['best_i2', "Name(id='best_i2', ctx=Load())"],
                                        ['copy_list', "Name(id='copy_list', ctx=Load())"],
                                        ['known_alleles', "Name(id='known_alleles', ctx=Load())"],
                                        ['num_to_id', "Name(id='num_to_id', ctx=Load())"]],
                   'historical_keywords': [],
                   'historical_line': 1493,
                   'index': 2,
                   'parent_type': 'Expr',
                   'target_keywords': [['best_i', "Name(id='best_i', ctx=Load())"],
                                       ['best_i2', "Name(id='best_i2', ctx=Load())"],
                                       ['copy_list', "Name(id='copy_list', ctx=Load())"],
                                       ['known_alleles', "Name(id='known_alleles', ctx=Load())"],
                                       ['num_to_id', "Name(id='num_to_id', ctx=Load())"]]}],
 'target_signature': {'defaults': [],
                      'kw_defaults': [None, None, None, None, None],
                      'kwarg': None,
                      'kwonly': ['best_i', 'best_i2', 'copy_list', 'known_alleles', 'num_to_id'],
                      'positional': ['classes', 'classes2', 'i', 'j', 'k'],
                      'posonly': [],
                      'vararg': None},
 'test_count': 12}


def ast_dump(node):

    return ast.dump(
        node,
        include_attributes=False,
    )


class AddCopyRefactorContractTests(unittest.TestCase):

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

        return path, source, tree


    def graph_and_method(self):

        _, _, tree = self.module_tree()

        graphs = [
            node
            for node in tree.body
            if (
                isinstance(node, ast.ClassDef)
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
                isinstance(node, ast.FunctionDef)
                and node.name == SPEC["method"]
            )
        ]

        self.assertEqual(
            len(methods),
            1,
        )

        return tree, graph, methods[0]


    def module_helper_node(self):

        _, _, tree = self.module_tree()

        helpers = [
            node
            for node in tree.body
            if (
                isinstance(node, ast.FunctionDef)
                and node.name == SPEC["helper"]
            )
        ]

        self.assertEqual(
            len(helpers),
            1,
            (
                SPEC["helper"]
                + " must exist exactly once "
                + "at module level"
            ),
        )

        return helpers[0]


    def direct_method_calls(self):

        _, _, method = self.graph_and_method()

        parents = {}

        for parent in ast.walk(method):

            for child in ast.iter_child_nodes(
                parent
            ):
                parents[id(child)] = parent


        def owner(node):

            current = node

            while id(current) in parents:

                current = parents[id(current)]

                if isinstance(
                    current,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                    ),
                ):
                    return current

            return None


        calls = [
            node
            for node in ast.walk(method)
            if (
                isinstance(node, ast.Call)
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


        return method, parents, calls


    # ========================================================
    # ROUGES AVANT EXTRACTION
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
            ast_dump(statement)
            for statement in helper.body
        )

        observed = hashlib.sha256(
            body_dump.encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            observed,
            SPEC["body_sha256"],
        )


    def test_helper_signature_matches_extracted_contract(self):

        helper = self.module_helper_node()

        observed = {
            "posonly": [
                arg.arg
                for arg in helper.args.posonlyargs
            ],

            "positional": [
                arg.arg
                for arg in helper.args.args
            ],

            "vararg": (
                helper.args.vararg.arg
                if helper.args.vararg is not None
                else None
            ),

            "kwonly": [
                arg.arg
                for arg in helper.args.kwonlyargs
            ],

            "kwarg": (
                helper.args.kwarg.arg
                if helper.args.kwarg is not None
                else None
            ),

            "defaults": [
                ast_dump(value)
                for value in helper.args.defaults
            ],

            "kw_defaults": [
                (
                    None
                    if value is None
                    else ast_dump(value)
                )
                for value in helper.args.kw_defaults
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

        for node in ast.walk(helper):

            if isinstance(
                node,
                interesting,
            ):

                name = type(node).__name__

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


        locals_ = set(parameters)


        for node in ast.walk(helper):

            if (
                isinstance(node, ast.Name)
                and isinstance(
                    node.ctx,
                    (
                        ast.Store,
                        ast.Del,
                    ),
                )
            ):
                locals_.add(node.id)


        loaded = {
            node.id
            for node in ast.walk(helper)
            if (
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Load)
            )
        }


        free = sorted(
            loaded
            - locals_
            - set(dir(builtins))
        )


        self.assertEqual(
            free,
            SPEC["globals"],
        )


    def test_guided_debruijn_no_longer_defines_nested_helper(self):

        _, _, method = self.graph_and_method()

        nested = [
            node.name
            for node in ast.walk(method)
            if (
                isinstance(node, ast.FunctionDef)
                and node is not method
                and node.name == SPEC["helper"]
            )
        ]


        self.assertEqual(
            nested,
            [],
        )


    def test_guided_debruijn_passes_closure_keywords(self):

        _, _, calls = self.direct_method_calls()

        observed = [
            [
                [
                    keyword.arg,
                    ast_dump(keyword.value),
                ]
                for keyword in call.keywords
            ]
            for call in calls
        ]


        expected = [
            item["target_keywords"]
            for item in SPEC["target_calls"]
        ]


        self.assertEqual(
            observed,
            expected,
        )


    # ========================================================
    # VERTS AVANT ET APRES EXTRACTION
    # ========================================================

    def test_guided_debruijn_keeps_historical_call_count(self):

        _, _, calls = self.direct_method_calls()

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_guided_debruijn_preserves_historical_arguments(self):

        _, _, calls = self.direct_method_calls()

        observed = [
            [
                ast_dump(arg)
                for arg in call.args
            ]
            for call in calls
        ]


        expected = [
            item["args"]
            for item in SPEC["target_calls"]
        ]


        self.assertEqual(
            observed,
            expected,
        )


    def test_guided_debruijn_preserves_historical_keywords(self):

        _, _, calls = self.direct_method_calls()

        for call, expected in zip(
            calls,
            SPEC["target_calls"],
        ):

            historical = expected[
                "historical_keywords"
            ]


            observed_prefix = [
                [
                    keyword.arg,
                    ast_dump(keyword.value),
                ]
                for keyword in call.keywords[
                    :len(historical)
                ]
            ]


            self.assertEqual(
                observed_prefix,
                historical,
            )


    def test_guided_debruijn_preserves_call_parent_types(self):

        _, parents, calls = (
            self.direct_method_calls()
        )

        observed = [
            type(
                parents[id(call)]
            ).__name__
            for call in calls
        ]


        expected = [
            item["parent_type"]
            for item in SPEC["target_calls"]
        ]


        self.assertEqual(
            observed,
            expected,
        )


    def test_guided_debruijn_preserves_call_sequence(self):

        _, parents, calls = (
            self.direct_method_calls()
        )

        observed = []


        for call, expected in zip(
            calls,
            SPEC["target_calls"],
        ):

            historical = expected[
                "historical_keywords"
            ]


            observed.append(
                {
                    "args": [
                        ast_dump(arg)
                        for arg in call.args
                    ],

                    "historical_keywords": [
                        [
                            keyword.arg,
                            ast_dump(keyword.value),
                        ]
                        for keyword in call.keywords[
                            :len(historical)
                        ]
                    ],

                    "parent_type": type(
                        parents[id(call)]
                    ).__name__,
                }
            )


        expected = [
            {
                "args": item["args"],

                "historical_keywords": (
                    item[
                        "historical_keywords"
                    ]
                ),

                "parent_type": (
                    item[
                        "parent_type"
                    ]
                ),
            }
            for item in SPEC["target_calls"]
        ]


        self.assertEqual(
            observed,
            expected,
        )


if __name__ == "__main__":
    unittest.main()
