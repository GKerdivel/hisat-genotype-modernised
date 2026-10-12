import ast
import builtins
import hashlib
from pathlib import Path
import symtable
import unittest

from hisatgenotype_modules import hisatgenotype_assembly_graph as assembly_graph


SPEC = {'body_sha256': '8c61e0e7d8aa9b7618c5744e716feccc37589875a59b828004ceff5d0d20b3c3',
 'call_count': 2,
 'calls': [{'args': ["Name(id='node_seq', ctx=Load())", "Name(id='id', ctx=Load())"],
            'historical_line': 788,
            'index': 1,
            'keywords': [],
            'lexical_owner': 'guided_DeBruijn',
            'parent_type': 'Expr'},
           {'args': ["Name(id='node_seq', ctx=Load())", "Name(id='id', ctx=Load())"],
            'historical_line': 1048,
            'index': 2,
            'keywords': [],
            'lexical_owner': 'guided_DeBruijn',
            'parent_type': 'Expr'}],
 'callsite_keywords_change': True,
 'child_helpers': [],
 'class': 'Graph',
 'closure': ['DRB1_debug', 'k', 'self'],
 'closure_parameters': ['DRB1_debug', 'k', 'self'],
 'contract_step': '7E48',
 'control_shape': {'Assert': 1, 'Continue': 1, 'For': 1, 'If': 4, 'While': 1},
 'expected_pre_refactor_failures': 7,
 'expected_pre_refactor_passes': 5,
 'extraction_mode': 'keyword-closure-extraction',
 'globals': ['get_major_nt', 'leftshift'],
 'helper': 'add_node_seq',
 'historical_definition': {'direct_in_owner_body': True,
                           'immediate_parent': 'FunctionDef',
                           'lexical_owner': 'guided_DeBruijn'},
 'historical_signature': {'defaults': [],
                          'kw_defaults': [],
                          'kwarg': None,
                          'kwonly': [],
                          'positional': ['node_seq', 'id'],
                          'posonly': [],
                          'vararg': None},
 'location': {'end': 784, 'lines': 26, 'start': 759},
 'module_helper_calls': [{'helper': 'get_major_nt', 'line': 769},
                         {'helper': 'leftshift', 'line': 783}],
 'mutated_closures': [],
 'mutated_globals': [],
 'mutation_contract': {'DRB1_debug': {'binding_reassignments': 0,
                                      'item_writes': 0,
                                      'mode': 'read-only',
                                      'mutating_method_calls': []},
                       'k': {'binding_reassignments': 0,
                             'item_writes': 0,
                             'mode': 'read-only',
                             'mutating_method_calls': []},
                       'self': {'binding_reassignments': 0,
                                'item_writes': 0,
                                'mode': 'read-only',
                                'mutating_method_calls': []}},
 'ordinal': 'tenth-helper',
 'phase': '7E',
 'risk_score': 104,
 'root_method': 'guided_DeBruijn',
 'self': {'method_calls': [], 'reads': ['backbone', 'nodes', 'other_nodes'], 'writes': []},
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['node_seq', 'id'],
               'posonly': [],
               'vararg': None},
 'step': '7E47',
 'target_calls': [{'args': ["Name(id='node_seq', ctx=Load())", "Name(id='id', ctx=Load())"],
                   'closure_keywords': [['DRB1_debug', "Name(id='DRB1_debug', ctx=Load())"],
                                        ['k', "Name(id='k', ctx=Load())"],
                                        ['self', "Name(id='self', ctx=Load())"]],
                   'historical_keywords': [],
                   'historical_line': 788,
                   'index': 1,
                   'lexical_owner': 'guided_DeBruijn',
                   'parent_type': 'Expr',
                   'target_keywords': [['DRB1_debug', "Name(id='DRB1_debug', ctx=Load())"],
                                       ['k', "Name(id='k', ctx=Load())"],
                                       ['self', "Name(id='self', ctx=Load())"]]},
                  {'args': ["Name(id='node_seq', ctx=Load())", "Name(id='id', ctx=Load())"],
                   'closure_keywords': [['DRB1_debug', "Name(id='DRB1_debug', ctx=Load())"],
                                        ['k', "Name(id='k', ctx=Load())"],
                                        ['self', "Name(id='self', ctx=Load())"]],
                   'historical_keywords': [],
                   'historical_line': 1048,
                   'index': 2,
                   'lexical_owner': 'guided_DeBruijn',
                   'parent_type': 'Expr',
                   'target_keywords': [['DRB1_debug', "Name(id='DRB1_debug', ctx=Load())"],
                                       ['k', "Name(id='k', ctx=Load())"],
                                       ['self', "Name(id='self', ctx=Load())"]]}],
 'target_signature': {'defaults': [],
                      'kw_defaults': [None, None, None],
                      'kwarg': None,
                      'kwonly': ['DRB1_debug', 'k', 'self'],
                      'positional': ['node_seq', 'id'],
                      'posonly': [],
                      'vararg': None},
 'test_count': 12}


def ast_dump(node):

    return ast.dump(
        node,
        include_attributes=False,
    )


class TenthHelperRefactorContractTests(unittest.TestCase):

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


    def root_method(self):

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
                and node.name == SPEC["root_method"]
            )
        ]

        self.assertEqual(
            len(methods),
            1,
        )

        return tree, methods[0]


    def parents(self, root):

        return {
            id(child): parent
            for parent in ast.walk(root)
            for child in ast.iter_child_nodes(parent)
        }


    def lexical_owner(
        self,
        node,
        parents,
    ):

        current = node

        while id(current) in parents:

            current = parents[
                id(current)
            ]

            if isinstance(
                current,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            ):
                return current

        return None


    def module_helper_node(self):

        _, _, tree = self.module_tree()

        matches = [
            node
            for node in tree.body
            if (
                isinstance(node, ast.FunctionDef)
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


    def direct_owner_calls(self):

        _, method = self.root_method()

        parents = self.parents(
            method
        )

        calls = [
            node
            for node in ast.walk(method)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == SPEC["helper"]
                and self.lexical_owner(
                    node,
                    parents,
                ) is method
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

        body = "\n".join(
            ast_dump(statement)
            for statement in helper.body
        )

        observed = hashlib.sha256(
            body.encode("utf-8")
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
                if helper.args.vararg
                else None
            ),

            "kwonly": [
                arg.arg
                for arg in helper.args.kwonlyargs
            ],

            "kwarg": (
                helper.args.kwarg.arg
                if helper.args.kwarg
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

        path, source, _ = self.module_tree()

        helper = self.module_helper_node()

        root = symtable.symtable(
            source,
            str(path),
            "exec",
        )

        matches = [
            table
            for table in root.get_children()
            if (
                table.get_name() == SPEC["helper"]
                and table.get_lineno() == helper.lineno
            )
        ]

        self.assertEqual(
            len(matches),
            1,
        )

        builtin_names = set(
            dir(builtins)
        )

        observed = sorted(
            symbol.get_name()
            for symbol in matches[0].get_symbols()
            if (
                symbol.is_global()
                and symbol.is_referenced()
                and symbol.get_name()
                not in builtin_names
                and symbol.get_name()
                != "__name__"
            )
        )

        self.assertEqual(
            observed,
            SPEC["globals"],
        )


    def test_root_method_no_longer_defines_nested_helper(self):

        _, method = self.root_method()

        nested = [
            node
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


    def test_owner_passes_closure_keywords(self):

        _, _, calls = (
            self.direct_owner_calls()
        )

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
            item["target_keywords"]
            for item in SPEC[
                "target_calls"
            ]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    # ========================================================
    # HISTORIQUES — VERTS AVANT ET APRES
    # ========================================================

    def test_owner_keeps_historical_call_count(self):

        _, _, calls = (
            self.direct_owner_calls()
        )

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_owner_preserves_historical_arguments(self):

        _, _, calls = (
            self.direct_owner_calls()
        )

        observed = [
            [
                ast_dump(arg)
                for arg in call.args
            ]
            for call in calls
        ]

        expected = [
            item["args"]
            for item in SPEC[
                "target_calls"
            ]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_preserves_historical_keywords(self):

        _, _, calls = (
            self.direct_owner_calls()
        )

        for call, expected in zip(
            calls,
            SPEC["target_calls"],
        ):

            historical = expected[
                "historical_keywords"
            ]

            observed = [
                [
                    keyword.arg,
                    ast_dump(
                        keyword.value
                    ),
                ]
                for keyword in call.keywords[
                    :len(historical)
                ]
            ]

            self.assertEqual(
                observed,
                historical,
            )


    def test_owner_preserves_call_parent_types(self):

        _, parents, calls = (
            self.direct_owner_calls()
        )

        observed = [
            type(
                parents[id(call)]
            ).__name__
            for call in calls
        ]

        expected = [
            item["parent_type"]
            for item in SPEC[
                "target_calls"
            ]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_preserves_call_sequence(self):

        _, parents, calls = (
            self.direct_owner_calls()
        )

        observed = []

        for call, expected in zip(
            calls,
            SPEC["target_calls"],
        ):

            historical = expected[
                "historical_keywords"
            ]

            observed.append({
                "args": [
                    ast_dump(arg)
                    for arg in call.args
                ],

                "historical_keywords": [
                    [
                        keyword.arg,
                        ast_dump(
                            keyword.value
                        ),
                    ]
                    for keyword in call.keywords[
                        :len(historical)
                    ]
                ],

                "parent_type": type(
                    parents[id(call)]
                ).__name__,
            })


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
            for item in SPEC[
                "target_calls"
            ]
        ]


        self.assertEqual(
            observed,
            expected,
        )


if __name__ == "__main__":
    unittest.main()
