"""Contracts for multiprocessing AsyncResult handling."""

from __future__ import annotations

import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]

LEGACY = (
    ROOT
    / "hisatgenotype_modules"
    / "_legacy_cli.py"
)

RBG = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_extract_RBG.py"
)

EXTRACT_VARS = (
    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_extract_vars.py"
)


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


def parse(path):
    return ast.parse(
        path.read_text(
            encoding="utf-8",
        ),
        filename=str(path),
    )


def parents(tree):
    result = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(
            parent
        ):
            result[child] = parent

    return result


def functions(tree, name):
    return [
        node
        for node in ast.walk(tree)
        if (
            isinstance(
                node,
                ast.FunctionDef,
            )
            and node.name == name
        )
    ]


def calls(scope, name):
    return [
        node
        for node in ast.walk(scope)
        if (
            isinstance(
                node,
                ast.Call,
            )
            and dotted_name(
                node.func
            ) == name
        )
    ]


def worker(call):
    if not call.args:
        return ""

    return dotted_name(
        call.args[0]
    )


def is_inside_async_results_append(
    call,
    parent_map,
):
    current = call

    while current in parent_map:
        current = parent_map[current]

        if (
            isinstance(
                current,
                ast.Call,
            )
            and dotted_name(
                current.func
            )
            == "async_results.append"
        ):
            return True

        if isinstance(
            current,
            ast.stmt,
        ):
            break

    return False


def finally_call_sets(scope):
    result = []

    for node in ast.walk(scope):
        if not isinstance(
            node,
            ast.Try,
        ):
            continue

        names = {
            dotted_name(call.func)
            for stmt in node.finalbody
            for call in ast.walk(stmt)
            if isinstance(
                call,
                ast.Call,
            )
        }

        result.append(names)

    return result


class AsyncPoolHardeningContractTests(
    unittest.TestCase
):

    def test_exactly_six_apply_async_sites_remain(
        self,
    ):
        total = 0

        for path in (
            LEGACY,
            RBG,
            EXTRACT_VARS,
        ):
            total += len(
                calls(
                    parse(path),
                    "pool.apply_async",
                )
            )

        self.assertEqual(
            total,
            6,
        )


    def test_five_collection_sites_are_observed(
        self,
    ):
        collected = 0
        logged = 0

        for path in (
            LEGACY,
            RBG,
            EXTRACT_VARS,
        ):
            tree = parse(path)
            parent_map = parents(tree)

            for call in calls(
                tree,
                "pool.apply_async",
            ):
                if (
                    is_inside_async_results_append(
                        call,
                        parent_map,
                    )
                ):
                    collected += 1
                    continue

                current = call

                while current in parent_map:
                    current = parent_map[current]

                    if isinstance(
                        current,
                        ast.Assign,
                    ):
                        target = ast.unparse(
                            current.targets[0]
                        )

                        if target.startswith(
                            "log["
                        ):
                            logged += 1

                        break

        self.assertEqual(
            collected,
            5,
        )

        self.assertEqual(
            logged,
            1,
        )


    def test_old_err_get_is_gone(
        self,
    ):
        tree = parse(LEGACY)

        self.assertEqual(
            calls(
                tree,
                "err.get",
            ),
            [],
        )


    def test_run_vars_checks_all_results_and_finalizes_pool(
        self,
    ):
        tree = parse(LEGACY)

        scope = functions(
            tree,
            "run_vars",
        )[0]

        self.assertEqual(
            len(
                calls(
                    scope,
                    "result.get",
                )
            ),
            1,
        )

        self.assertTrue(
            any(
                {
                    "pool.close",
                    "pool.join",
                }.issubset(names)
                for names
                in finally_call_sets(
                    scope
                )
            )
        )


    def test_extract_bam_pool_checks_all_results(
        self,
    ):
        tree = parse(LEGACY)

        scope = functions(
            tree,
            "typing_process",
        )[0]

        worker_calls = [
            call
            for call in calls(
                scope,
                "pool.apply_async",
            )
            if worker(call)
            == "extract_bam"
        ]

        self.assertEqual(
            len(worker_calls),
            1,
        )

        parent_map = parents(tree)

        self.assertTrue(
            is_inside_async_results_append(
                worker_calls[0],
                parent_map,
            )
        )

        self.assertEqual(
            len(
                calls(
                    scope,
                    "result.get",
                )
            ),
            1,
        )

        self.assertTrue(
            any(
                {
                    "pool.close",
                    "pool.join",
                }.issubset(names)
                for names
                in finally_call_sets(
                    scope
                )
            )
        )


    def test_write_msf_checks_worker_results(
        self,
    ):
        tree = parse(RBG)

        scope = functions(
            tree,
            "write_msf",
        )[0]

        async_calls = calls(
            scope,
            "pool.apply_async",
        )

        self.assertEqual(
            len(async_calls),
            2,
        )

        parent_map = parents(tree)

        self.assertTrue(
            all(
                is_inside_async_results_append(
                    call,
                    parent_map,
                )
                for call in async_calls
            )
        )

        self.assertEqual(
            len(
                calls(
                    scope,
                    "result.get",
                )
            ),
            1,
        )

        self.assertTrue(
            any(
                {
                    "pool.close",
                    "pool.join",
                }.issubset(names)
                for names
                in finally_call_sets(
                    scope
                )
            )
        )


    def test_extract_vars_tool_checks_worker_results(
        self,
    ):
        tree = parse(
            EXTRACT_VARS
        )

        async_calls = calls(
            tree,
            "pool.apply_async",
        )

        self.assertEqual(
            len(async_calls),
            1,
        )

        parent_map = parents(tree)

        self.assertTrue(
            is_inside_async_results_append(
                async_calls[0],
                parent_map,
            )
        )

        self.assertEqual(
            len(
                calls(
                    tree,
                    "result.get",
                )
            ),
            1,
        )

        self.assertTrue(
            any(
                {
                    "pool.close",
                    "pool.join",
                }.issubset(names)
                for names
                in finally_call_sets(
                    tree
                )
            )
        )


    def test_genotyping_worker_errors_remain_logged(
        self,
    ):
        tree = parse(LEGACY)

        scope = functions(
            tree,
            "typing_process",
        )[0]

        genotyping_calls = [
            call
            for call in calls(
                scope,
                "pool.apply_async",
            )
            if worker(call)
            == "genotyping_locus"
        ]

        self.assertEqual(
            len(genotyping_calls),
            1,
        )

        self.assertEqual(
            len(
                calls(
                    scope,
                    "x.get",
                )
            ),
            1,
        )

        handlers = [
            handler
            for node in ast.walk(scope)
            if isinstance(
                node,
                ast.Try,
            )
            for handler in node.handlers
            if (
                isinstance(
                    handler.type,
                    ast.Name,
                )
                and handler.type.id
                == "Exception"
            )
        ]

        self.assertGreaterEqual(
            len(handlers),
            1,
        )

        self.assertGreaterEqual(
            len(
                calls(
                    scope,
                    "traceback.format_exc",
                )
            ),
            1,
        )

        # Pool join must now survive an
        # exception while producing the log.
        self.assertTrue(
            any(
                "pool.join"
                in names
                for names
                in finally_call_sets(
                    scope
                )
            )
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
