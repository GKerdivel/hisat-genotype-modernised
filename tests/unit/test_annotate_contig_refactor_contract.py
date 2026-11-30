from pathlib import Path
import ast
import builtins
import hashlib
import symtable
import unittest


SPEC = {'body_sha256': 'c865cb7a1d6a003f9d1be06ba48f46f8c4712d9bdbd9fef02140f6b87d9b12e4',
 'call_count': 1,
 'closure_mutation_profile': {'equiv_list': {'attribute_writes': 0,
                                             'binding_reassignments': 0,
                                             'item_writes': 0,
                                             'mode': 'read-only',
                                             'mutating_method_calls': []},
                              'num_to_id': {'attribute_writes': 0,
                                            'binding_reassignments': 0,
                                            'item_writes': 0,
                                            'mode': 'read-only',
                                            'mutating_method_calls': []},
                              'self': {'attribute_writes': 0,
                                       'binding_reassignments': 0,
                                       'item_writes': 0,
                                       'mode': 'read-only',
                                       'mutating_method_calls': []}},
 'closure_parameters': ['equiv_list', 'num_to_id', 'self'],
 'contract_step': '7E53R2',
 'control_shape': {'Assert': 2, 'For': 10, 'If': 6, 'Return': 1},
 'expected_red_failure_count': 7,
 'expected_red_failures': ['test_helper_body_ast_fingerprint_is_preserved',
                           'test_helper_control_flow_shape_is_preserved',
                           'test_helper_global_dependencies_are_preserved',
                           'test_helper_is_module_level',
                           'test_helper_signature_matches_extracted_contract',
                           'test_owner_passes_closure_keywords',
                           'test_root_method_no_longer_defines_nested_helper'],
 'expected_test_count': 12,
 'extraction_mode': 'indirect-while-keyword-closure-extraction',
 'flags': {'contains_global_statement': False,
           'contains_nonlocal_statement': False,
           'decorator_count': 0,
           'has_kwonly_defaults': False,
           'has_positional_defaults': True,
           'parameter_annotations': {},
           'return_annotation': None},
 'globals': ['SANITY_CHECK', 'jaccard', 'sys', 'viterbi_path'],
 'helper': 'annotate_contig',
 'historical_definition': {'container_direct_in_owner_body': True,
                           'container_field': 'body',
                           'container_test_ast': 'Constant(value=True)',
                           'direct_in_owner_body': False,
                           'immediate_parent': 'While',
                           'lexical_owner': 'guided_DeBruijn'},
 'historical_signature': {'defaults': ['Constant(value=False)'],
                          'kw_defaults': [],
                          'kwarg': None,
                          'kwonly': [],
                          'positional': ['viterbi'],
                          'posonly': [],
                          'vararg': None},
 'module_helper_calls': [{'helper': 'jaccard', 'line': 1274}],
 'mutated_closures': [],
 'mutated_globals': [],
 'phase': '7E',
 'root_class': 'Graph',
 'root_method': 'guided_DeBruijn',
 'self': {'method_calls': [],
          'reads': ['nodes2', 'predicted_allele_nodes'],
          'writes': []},
 'target_calls': [{'args': ['Constant(value=True)'],
                   'historical_keywords': [],
                   'parent_type': 'Assign',
                   'target_keywords': [['equiv_list',
                                        "Name(id='equiv_list', ctx=Load())"],
                                       ['num_to_id',
                                        "Name(id='num_to_id', ctx=Load())"],
                                       ['self', "Name(id='self', ctx=Load())"]]}],
 'target_signature': {'defaults': ['Constant(value=False)'],
                      'kw_defaults': [None, None, None],
                      'kwarg': None,
                      'kwonly': ['equiv_list', 'num_to_id', 'self'],
                      'positional': ['viterbi'],
                      'posonly': [],
                      'vararg': None},
 'warnings': ['positional-defaults']}


ROOT = Path(__file__).resolve().parents[2]

RUNTIME = (
    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_assembly_graph.py"
)


def dump(node):
    return ast.dump(
        node,
        include_attributes=False,
    )


def unique(nodes, description):
    if len(nodes) != 1:
        raise AssertionError(
            f"{description}: expected exactly one; "
            f"observed {len(nodes)}"
        )
    return nodes[0]


def body_sha(node):
    text = "\n".join(
        dump(statement)
        for statement in node.body
    )

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def signature(node):
    args = node.args

    return {
        "posonly": [
            x.arg for x in args.posonlyargs
        ],
        "positional": [
            x.arg for x in args.args
        ],
        "vararg": (
            args.vararg.arg
            if args.vararg
            else None
        ),
        "kwonly": [
            x.arg for x in args.kwonlyargs
        ],
        "kwarg": (
            args.kwarg.arg
            if args.kwarg
            else None
        ),
        "defaults": [
            dump(x)
            for x in args.defaults
        ],
        "kw_defaults": [
            None
            if x is None
            else dump(x)
            for x in args.kw_defaults
        ],
    }


def scoped_nodes(function):
    stack = list(
        reversed(function.body)
    )

    while stack:
        node = stack.pop()

        yield node

        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.Lambda,
                ast.ClassDef,
            ),
        ):
            continue

        stack.extend(
            reversed(
                list(
                    ast.iter_child_nodes(node)
                )
            )
        )


def control_shape(function):
    result = {}

    interesting = (
        ast.If,
        ast.IfExp,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.With,
        ast.AsyncWith,
        ast.Return,
        ast.Raise,
        ast.Break,
        ast.Continue,
        ast.Assert,
    )

    for node in scoped_nodes(function):
        if isinstance(
            node,
            interesting,
        ):
            name = type(node).__name__

            result[name] = (
                result.get(name, 0)
                + 1
            )

    return result


class EleventhHelperRefactorContractTests(
    unittest.TestCase
):

    def load_runtime(self):
        source = RUNTIME.read_text(
            encoding="utf-8"
        )

        tree = ast.parse(
            source,
            filename=str(RUNTIME),
        )

        return source, tree


    def root_method(self):
        source, tree = (
            self.load_runtime()
        )

        graph = unique(
            [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.ClassDef,
                    )
                    and node.name
                    == SPEC["root_class"]
                )
            ],
            SPEC["root_class"],
        )

        method = unique(
            [
                node
                for node in graph.body
                if (
                    isinstance(
                        node,
                        ast.FunctionDef,
                    )
                    and node.name
                    == SPEC["root_method"]
                )
            ],
            SPEC["root_method"],
        )

        return (
            source,
            tree,
            graph,
            method,
        )


    def module_helper_node(self):
        source, tree = (
            self.load_runtime()
        )

        matches = [
            node
            for node in tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == SPEC["helper"]
            )
        ]

        self.assertEqual(
            len(matches),
            1,
            (
                f"{SPEC['helper']} must exist "
                "exactly once at module level"
            ),
        )

        return (
            source,
            tree,
            matches[0],
        )


    def parents(self, root):
        return {
            id(child): parent
            for parent in ast.walk(root)
            for child
            in ast.iter_child_nodes(
                parent
            )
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


    def direct_owner_calls(self):
        (
            source,
            tree,
            graph,
            method,
        ) = self.root_method()

        parents = self.parents(
            method
        )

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
                and node.func.id
                == SPEC["helper"]
                and self.lexical_owner(
                    node,
                    parents,
                )
                is method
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
            source,
            method,
            parents,
            calls,
        )


    def globals_for_helper(
        self,
        source,
        helper,
    ):
        root = symtable.symtable(
            source,
            str(RUNTIME),
            "exec",
        )

        def all_tables(table):
            yield table

            for child in (
                table.get_children()
            ):
                yield from all_tables(
                    child
                )

        matches = [
            table
            for table in all_tables(
                root
            )
            if (
                table.get_name()
                == SPEC["helper"]
                and table.get_lineno()
                == helper.lineno
            )
        ]

        self.assertEqual(
            len(matches),
            1,
        )

        table = matches[0]

        builtin_names = set(
            dir(builtins)
        )

        return sorted(
            symbol.get_name()
            for symbol
            in table.get_symbols()
            if (
                symbol.is_global()
                and symbol.is_referenced()
                and symbol.get_name()
                not in builtin_names
                and symbol.get_name()
                != "__name__"
            )
        )


    # ========================================================
    # Tests helper extrait
    # ========================================================

    def test_helper_is_module_level(
        self
    ):
        self.module_helper_node()


    def test_helper_body_ast_fingerprint_is_preserved(
        self
    ):
        (
            source,
            tree,
            helper,
        ) = self.module_helper_node()

        self.assertEqual(
            body_sha(helper),
            SPEC["body_sha256"],
        )


    def test_helper_signature_matches_extracted_contract(
        self
    ):
        (
            source,
            tree,
            helper,
        ) = self.module_helper_node()

        self.assertEqual(
            signature(helper),
            SPEC["target_signature"],
        )


    def test_helper_control_flow_shape_is_preserved(
        self
    ):
        (
            source,
            tree,
            helper,
        ) = self.module_helper_node()

        self.assertEqual(
            control_shape(helper),
            SPEC["control_shape"],
        )


    def test_helper_global_dependencies_are_preserved(
        self
    ):
        (
            source,
            tree,
            helper,
        ) = self.module_helper_node()

        self.assertEqual(
            self.globals_for_helper(
                source,
                helper,
            ),
            sorted(
                SPEC["globals"]
            ),
        )


    # ========================================================
    # Tests owner / call-sites
    # ========================================================

    def test_root_method_no_longer_defines_nested_helper(
        self
    ):
        (
            source,
            tree,
            graph,
            method,
        ) = self.root_method()

        nested = [
            node
            for node in ast.walk(
                method
            )
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node is not method
                and node.name
                == SPEC["helper"]
            )
        ]

        self.assertEqual(
            nested,
            [],
        )


    def test_owner_keeps_historical_call_count(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        self.assertEqual(
            len(calls),
            SPEC["call_count"],
        )


    def test_owner_preserves_historical_arguments(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        observed = [
            [
                dump(arg)
                for arg in call.args
            ]
            for call in calls
        ]

        expected = [
            item["args"]
            for item
            in SPEC["target_calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_preserves_historical_keywords(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        observed = []

        for call, target in zip(
            calls,
            SPEC["target_calls"],
        ):
            keywords = [
                [
                    kw.arg,
                    dump(kw.value),
                ]
                for kw in call.keywords
            ]

            historical_count = len(
                target[
                    "historical_keywords"
                ]
            )

            observed.append(
                keywords[
                    :historical_count
                ]
            )

        expected = [
            item[
                "historical_keywords"
            ]
            for item
            in SPEC["target_calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_passes_closure_keywords(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        observed = [
            [
                [
                    kw.arg,
                    dump(kw.value),
                ]
                for kw in call.keywords
            ]
            for call in calls
        ]

        expected = [
            item[
                "target_keywords"
            ]
            for item
            in SPEC["target_calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_preserves_call_parent_types(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        observed = [
            type(
                parents[id(call)]
            ).__name__
            for call in calls
        ]

        expected = [
            item["parent_type"]
            for item
            in SPEC["target_calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


    def test_owner_preserves_call_sequence(
        self
    ):
        (
            source,
            method,
            parents,
            calls,
        ) = self.direct_owner_calls()

        observed = [
            {
                "args": [
                    dump(arg)
                    for arg in call.args
                ],
                "parent_type": type(
                    parents[id(call)]
                ).__name__,
            }
            for call in calls
        ]

        expected = [
            {
                "args": item["args"],
                "parent_type": (
                    item["parent_type"]
                ),
            }
            for item
            in SPEC["target_calls"]
        ]

        self.assertEqual(
            observed,
            expected,
        )


if __name__ == "__main__":
    unittest.main()
