import ast
import builtins
import hashlib
from pathlib import Path
import symtable
import unittest

from hisatgenotype_modules import hisatgenotype_assembly_graph as assembly_graph


SPEC = {'body_sha256': '2d133ef5eb361d777bd1a40468bcebb6d54831d8bb4f303904408d20f612c0e6',
 'call_count': 1,
 'calls': [{'args': ["Name(id='node_vars', ctx=Load())", "Name(id='allele_vars', ctx=Load())"],
            'historical_line': 1271,
            'index': 1,
            'keywords': [],
            'lexical_owner': 'annotate_contig',
            'parent_type': 'Call'}],
 'child_helpers': [],
 'class': 'Graph',
 'closure': [],
 'closure_parameters': [],
 'contract_step': '7E38',
 'control_shape': {'Return': 1},
 'expected_pre_refactor_failures': 6,
 'expected_pre_refactor_passes': 6,
 'globals': ['math'],
 'helper': 'jaccard',
 'historical_definition': {'immediate_parent': 'If',
                           'lexical_depth': 2,
                           'lexical_owner': 'annotate_contig'},
 'historical_signature': {'defaults': [],
                          'kw_defaults': [],
                          'kwarg': None,
                          'kwonly': [],
                          'positional': ['setA', 'setB'],
                          'posonly': [],
                          'vararg': None},
 'incoming_helper_calls': [{'helper': 'annotate_contig', 'line': 1271}],
 'location': {'end': 1233, 'lines': 6, 'start': 1228},
 'mutated_closures': [],
 'mutated_globals': [],
 'mutation_contract': {},
 'ordinal': 'eighth-helper',
 'outgoing_helper_calls': [],
 'phase': '7E',
 'risk_score': 22,
 'root_method': 'guided_DeBruijn',
 'self': {'method_calls': [], 'reads': [], 'writes': []},
 'signature': {'defaults': [],
               'kw_defaults': [],
               'kwarg': None,
               'kwonly': [],
               'positional': ['setA', 'setB'],
               'posonly': [],
               'vararg': None},
 'step': '7E37',
 'target_calls': [{'args': ["Name(id='node_vars', ctx=Load())",
                            "Name(id='allele_vars', ctx=Load())"],
                   'closure_keywords': [],
                   'historical_keywords': [],
                   'historical_line': 1271,
                   'index': 1,
                   'lexical_owner': 'annotate_contig',
                   'parent_type': 'Call',
                   'target_keywords': []}],
 'target_signature': {'defaults': [],
                      'kw_defaults': [],
                      'kwarg': None,
                      'kwonly': [],
                      'positional': ['setA', 'setB'],
                      'posonly': [],
                      'vararg': None},
 'test_count': 12,
 'zero_closure_helper': True}


def ast_dump(node):

    return ast.dump(
        node,
        include_attributes=False,
    )


class LeafHelperRefactorContractTests(unittest.TestCase):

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

        graph = next(
            node
            for node in tree.body
            if (
                isinstance(node, ast.ClassDef)
                and node.name == SPEC["class"]
            )
        )

        method = next(
            node
            for node in graph.body
            if (
                isinstance(node, ast.FunctionDef)
                and node.name == SPEC["root_method"]
            )
        )

        return tree, method


    def parents(self, root):

        result = {}

        for parent in ast.walk(root):

            for child in ast.iter_child_nodes(
                parent
            ):
                result[id(child)] = parent

        return result


    def lexical_owner(self, node, parents):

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


    def historical_owner_node(self):

        tree, method = self.root_method()

        owner_name = SPEC[
            "historical_definition"
        ][
            "lexical_owner"
        ]


        # Cas où l'owner historique est directement
        # guided_DeBruijn lui-même.
        if owner_name == SPEC[
            "root_method"
        ]:

            return method, method


        # Etat historique :
        # l'owner est encore imbriqué dans guided_DeBruijn.
        nested_matches = [
            node
            for node in ast.walk(method)
            if (
                isinstance(node, ast.FunctionDef)
                and node is not method
                and node.name == owner_name
            )
        ]


        if len(nested_matches) == 1:

            return (
                method,
                nested_matches[0],
            )


        # S'il n'est plus nested, il doit avoir
        # complètement disparu du root avant que
        # nous acceptions un owner module-level.
        self.assertEqual(
            len(nested_matches),
            0,
        )


        module_matches = [
            node
            for node in tree.body
            if (
                isinstance(node, ast.FunctionDef)
                and node.name == owner_name
            )
        ]


        self.assertEqual(
            len(module_matches),
            1,
        )


        return (
            method,
            module_matches[0],
        )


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

        method, owner = (
            self.historical_owner_node()
        )


        # Important :
        # la parent map doit être construite à partir
        # de l'owner lui-même.
        #
        # Cela fonctionne aussi bien lorsque
        # annotate_contig est nested que lorsqu'il
        # est devenu module-level.
        parents = self.parents(
            owner
        )


        calls = [
            node
            for node in ast.walk(owner)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == SPEC["helper"]
                and self.lexical_owner(
                    node,
                    parents,
                ) is owner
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
            owner,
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
                    observed.get(name, 0)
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

        _, _, _, calls = (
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
    # VERTS AVANT ET APRES EXTRACTION
    # ========================================================

    def test_owner_keeps_historical_call_count(self):

        _, _, _, calls = (
            self.direct_owner_calls()
        )

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_owner_preserves_historical_arguments(self):

        _, _, _, calls = (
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

        _, _, _, calls = (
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

        _, _, parents, calls = (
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

        _, _, parents, calls = (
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
