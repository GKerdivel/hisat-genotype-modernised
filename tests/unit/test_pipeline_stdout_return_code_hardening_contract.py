"""Contracts for phase 6.9C3B stdout-consuming pipelines."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


TARGETS = (
    (
        "etc/hisatgenotype_hla_cyp.py",
        "HLA_typing",
        "bamview_proc",
        "alignview_proc",
        True,
    ),

    (
        "hisatgenotype_modules/"
        "_legacy_cli.py",
        "reads_from_bam",
        "bamview_proc",
        "alignview_proc",
        False,
    ),

    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_common.py",
        "get_pair_interdist",
        "bamview_proc",
        "alignview_proc",
        False,
    ),

    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_core.py",
        "typing",
        "bamview_proc",
        "alignview_proc",
        True,
    ),

    (
        "hisatgenotype_tools/"
        "hisatgenotype_legacy.py",
        "extract_reads",
        "bamview_proc",
        "alignview_proc",
        False,
    ),
)


def dotted_name(node):
    if isinstance(
        node,
        ast.Name,
    ):
        return node.id

    if isinstance(
        node,
        ast.Attribute,
    ):
        prefix = dotted_name(
            node.value
        )

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


def find_function(
    tree,
    name,
):
    functions = [
        node
        for node in tree.body
        if (
            isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name == name
        )
    ]

    if len(functions) != 1:
        raise AssertionError(
            (
                name,
                len(functions),
            )
        )

    return functions[0]


def named_calls(
    function,
    name,
):
    return sorted(
        [
            node
            for node in ast.walk(
                function
            )
            if (
                isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == name
            )
        ],
        key=lambda node:
        node.lineno,
    )


def stdout_loops(
    function,
    consumer,
):
    return sorted(
        [
            node
            for node in ast.walk(
                function
            )
            if (
                isinstance(
                    node,
                    ast.For,
                )
                and isinstance(
                    node.iter,
                    ast.Attribute,
                )
                and node.iter.attr
                == "stdout"
                and isinstance(
                    node.iter.value,
                    ast.Name,
                )
                and node.iter.value.id
                == consumer
            )
        ],
        key=lambda node:
        node.lineno,
    )


def graph_test(node):
    return (
        isinstance(
            node,
            ast.Compare,
        )
        and isinstance(
            node.left,
            ast.Name,
        )
        and node.left.id
        == "index_type"
        and len(
            node.comparators
        ) == 1
        and isinstance(
            node.comparators[0],
            ast.Constant,
        )
        and node.comparators[0].value
        == "graph"
    )


def parent_map(tree):
    parents = {}

    for parent in ast.walk(tree):
        for child in (
            ast.iter_child_nodes(
                parent
            )
        ):
            parents[child] = parent

    return parents


def under_graph_branch(
    node,
    parents,
):
    current = node

    while current in parents:
        current = parents[
            current
        ]

        if not (
            isinstance(
                current,
                ast.If,
            )
            and graph_test(
                current.test
            )
        ):
            continue

        for statement in (
            current.body
        ):
            if (
                statement.lineno
                <= node.lineno
                <= statement.end_lineno
            ):
                return True

    return False


class PipelineStdoutReturnCodeContractTests(
    unittest.TestCase
):
    def test_five_stdout_pipelines_have_complete_lifecycle(
        self,
    ):
        total = 0

        for (
            relative,
            scope,
            producer,
            consumer,
            hybrid,
        ) in TARGETS:

            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            parents = parent_map(
                tree
            )

            function = find_function(
                tree,
                scope,
            )


            closes = named_calls(
                function,
                (
                    f"{producer}."
                    "stdout.close"
                ),
            )

            consumer_waits = (
                named_calls(
                    function,
                    f"{consumer}.wait",
                )
            )

            producer_waits = (
                named_calls(
                    function,
                    f"{producer}.wait",
                )
            )


            checks = [
                node
                for node in ast.walk(
                    function
                )
                if (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    )
                    == "check_pipeline_returncodes"
                    and len(
                        node.args
                    ) == 2
                    and isinstance(
                        node.args[0],
                        ast.Name,
                    )
                    and isinstance(
                        node.args[1],
                        ast.Name,
                    )
                    and node.args[0].id
                    == producer
                    and node.args[1].id
                    == consumer
                )
            ]


            loops = stdout_loops(
                function,
                consumer,
            )


            if hybrid:
                loops = [
                    loop
                    for loop in loops
                    if under_graph_branch(
                        loop,
                        parents,
                    )
                ]


            self.assertEqual(
                len(loops),
                1,
                (
                    relative,
                    scope,
                    "stdout loop",
                ),
            )

            self.assertGreaterEqual(
                len(closes),
                1,
                (
                    relative,
                    scope,
                    "close",
                ),
            )

            self.assertGreaterEqual(
                len(consumer_waits),
                1,
                (
                    relative,
                    scope,
                    "consumer wait",
                ),
            )

            self.assertEqual(
                len(producer_waits),
                1,
                (
                    relative,
                    scope,
                    "producer wait",
                ),
            )

            self.assertEqual(
                len(checks),
                1,
                (
                    relative,
                    scope,
                    "pipeline check",
                ),
            )


            loop = loops[0]

            close_before = [
                node
                for node in closes
                if node.lineno
                < loop.lineno
            ]

            consumer_after = [
                node
                for node
                in consumer_waits
                if node.lineno
                > loop.end_lineno
            ]

            producer_after = [
                node
                for node
                in producer_waits
                if node.lineno
                > loop.end_lineno
            ]


            self.assertTrue(
                close_before,
                (
                    relative,
                    scope,
                    "close before drain",
                ),
            )

            self.assertTrue(
                consumer_after,
                (
                    relative,
                    scope,
                    "consumer wait after drain",
                ),
            )

            self.assertTrue(
                producer_after,
                (
                    relative,
                    scope,
                    "producer wait after drain",
                ),
            )


            consumer_wait = min(
                consumer_after,
                key=lambda node:
                node.lineno,
            )

            producer_wait = (
                producer_after[0]
            )

            check = checks[0]


            self.assertLess(
                loop.end_lineno,
                consumer_wait.lineno,
            )

            self.assertLess(
                consumer_wait.lineno,
                producer_wait.lineno,
            )

            self.assertLess(
                producer_wait.lineno,
                check.lineno,
            )


            if hybrid:
                self.assertTrue(
                    under_graph_branch(
                        producer_wait,
                        parents,
                    ),
                    (
                        relative,
                        scope,
                        "producer wait "
                        "must remain graph-only",
                    ),
                )

                self.assertTrue(
                    under_graph_branch(
                        check,
                        parents,
                    ),
                    (
                        relative,
                        scope,
                        "pipeline check "
                        "must remain graph-only",
                    ),
                )


            total += 1


        self.assertEqual(
            total,
            5,
        )


    def test_target_files_import_pipeline_helper(
        self,
    ):
        files = {
            target[0]
            for target in TARGETS
        }

        for relative in files:
            path = ROOT / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            imports = [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.ImportFrom,
                    )
                    and node.module
                    and node.module.endswith(
                        "_command_runner"
                    )
                    and any(
                        alias.name
                        == "check_pipeline_returncodes"
                        for alias in node.names
                    )
                )
            ]

            self.assertEqual(
                len(imports),
                1,
                relative,
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
