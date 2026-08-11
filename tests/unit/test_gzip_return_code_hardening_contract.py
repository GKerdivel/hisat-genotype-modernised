"""Contracts for phase 6.9C4 gzip process hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


TARGETS = {
    "hisatgenotype_modules/_legacy_cli.py": (
        "reads_from_bam",
        3,
        2,
    ),

    (
        "hisatgenotype_modules/"
        "hisatgenotype_typing_process.py"
    ): (
        "extract_reads.work",
        6,
        4,
    ),

    (
        "hisatgenotype_tools/"
        "hisatgenotype_legacy.py"
    ): (
        "extract_reads",
        3,
        2,
    ),
}


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(
            node.value
        )

        return (
            f"{prefix}.{node.attr}"
            if prefix
            else node.attr
        )

    return ""


def iter_functions_with_qualname(
    node,
    prefix="",
):
    for child in ast.iter_child_nodes(
        node
    ):
        if isinstance(
            child,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            qualname = (
                f"{prefix}.{child.name}"
                if prefix
                else child.name
            )

            yield qualname, child

            yield from iter_functions_with_qualname(
                child,
                qualname,
            )

        elif isinstance(
            child,
            ast.ClassDef,
        ):
            qualname = (
                f"{prefix}.{child.name}"
                if prefix
                else child.name
            )

            yield from iter_functions_with_qualname(
                child,
                qualname,
            )

        else:
            yield from iter_functions_with_qualname(
                child,
                prefix,
            )


def find_function(
    tree,
    qualname,
):
    matches = [
        node
        for name, node
        in iter_functions_with_qualname(
            tree
        )
        if name == qualname
    ]

    if len(matches) != 1:
        raise AssertionError(
            (
                qualname,
                len(matches),
            )
        )

    return matches[0]


def is_gzip_spawn(call):
    return (
        isinstance(call, ast.Call)
        and dotted_name(
            call.func
        ) == "spawn_command"
        and call.args
        and isinstance(
            call.args[0],
            ast.List,
        )
        and len(
            call.args[0].elts
        ) == 1
        and isinstance(
            call.args[0].elts[0],
            ast.Constant,
        )
        and call.args[0].elts[0].value
        == "gzip"
    )


def close_owner(statement):
    if not (
        isinstance(
            statement,
            ast.Expr,
        )
        and isinstance(
            statement.value,
            ast.Call,
        )
    ):
        return None

    name = dotted_name(
        statement.value.func
    )

    for process in (
        "gzip1_proc",
        "gzip2_proc",
    ):
        if (
            name
            == f"{process}.stdin.close"
        ):
            return process

    return None


def wait_owner(statement):
    if not (
        isinstance(
            statement,
            ast.Expr,
        )
        and isinstance(
            statement.value,
            ast.Call,
        )
    ):
        return None

    name = dotted_name(
        statement.value.func
    )

    for process in (
        "gzip1_proc",
        "gzip2_proc",
    ):
        if (
            name
            == f"{process}.wait"
        ):
            return process

    return None


def check_owner(statement):
    if not (
        isinstance(
            statement,
            ast.Expr,
        )
        and isinstance(
            statement.value,
            ast.Call,
        )
    ):
        return None

    call = statement.value

    if not (
        dotted_name(
            call.func
        ) == "check_process_returncode"
        and len(call.args) == 1
        and isinstance(
            call.args[0],
            ast.Name,
        )
        and call.args[0].id
        in {
            "gzip1_proc",
            "gzip2_proc",
        }
    ):
        return None

    return call.args[0].id


class GzipReturnCodeHardeningContractTests(
    unittest.TestCase
):
    def load_target(
        self,
        relative,
        qualname,
    ):
        path = ROOT / relative

        tree = ast.parse(
            path.read_text(
                encoding="utf-8",
            ),
            filename=str(path),
        )

        function = find_function(
            tree,
            qualname,
        )

        return path, tree, function


    def test_exactly_twelve_gzip_spawn_sites_exist(
        self,
    ):
        total = 0

        for relative, (
            qualname,
            expected_spawn,
            _expected_finalizers,
        ) in TARGETS.items():

            _path, _tree, function = (
                self.load_target(
                    relative,
                    qualname,
                )
            )

            count = sum(
                is_gzip_spawn(node)
                for node in ast.walk(
                    function
                )
                if isinstance(
                    node,
                    ast.Call,
                )
            )

            self.assertEqual(
                count,
                expected_spawn,
                relative,
            )

            total += count


        self.assertEqual(
            total,
            12,
        )


    def test_eight_dynamic_finalizers_are_close_wait_check(
        self,
    ):
        total = 0

        for relative, (
            qualname,
            _expected_spawn,
            expected_finalizers,
        ) in TARGETS.items():

            _path, _tree, function = (
                self.load_target(
                    relative,
                    qualname,
                )
            )

            observed = []


            for parent in ast.walk(
                function
            ):
                for _field, value in (
                    ast.iter_fields(parent)
                ):
                    if not isinstance(
                        value,
                        list,
                    ):
                        continue

                    for index in range(
                        len(value) - 2
                    ):
                        close = value[index]

                        wait = value[
                            index + 1
                        ]

                        check = value[
                            index + 2
                        ]


                        process = close_owner(
                            close
                        )

                        if process is None:
                            continue


                        if (
                            wait_owner(wait)
                            != process
                        ):
                            continue


                        if (
                            check_owner(check)
                            != process
                        ):
                            continue


                        observed.append(
                            (
                                close.lineno,
                                process,
                            )
                        )


            self.assertEqual(
                len(observed),
                expected_finalizers,
                (
                    relative,
                    observed,
                ),
            )

            total += len(
                observed
            )


        self.assertEqual(
            total,
            8,
        )


    def test_every_gzip_close_is_immediately_waited_and_checked(
        self,
    ):
        for relative, (
            qualname,
            _expected_spawn,
            expected_finalizers,
        ) in TARGETS.items():

            _path, _tree, function = (
                self.load_target(
                    relative,
                    qualname,
                )
            )

            close_count = 0


            for parent in ast.walk(
                function
            ):
                for _field, value in (
                    ast.iter_fields(parent)
                ):
                    if not isinstance(
                        value,
                        list,
                    ):
                        continue

                    for index, statement in enumerate(
                        value
                    ):
                        process = close_owner(
                            statement
                        )

                        if process is None:
                            continue

                        close_count += 1


                        self.assertLess(
                            index + 2,
                            len(value),
                            (
                                relative,
                                statement.lineno,
                            ),
                        )


                        self.assertEqual(
                            wait_owner(
                                value[
                                    index + 1
                                ]
                            ),
                            process,
                            (
                                relative,
                                statement.lineno,
                                "wait",
                            ),
                        )


                        self.assertEqual(
                            check_owner(
                                value[
                                    index + 2
                                ]
                            ),
                            process,
                            (
                                relative,
                                statement.lineno,
                                "check",
                            ),
                        )


            self.assertEqual(
                close_count,
                expected_finalizers,
                relative,
            )


    def test_gzip2_checks_remain_under_paired_branch(
        self,
    ):
        for relative, (
            qualname,
            _expected_spawn,
            _expected_finalizers,
        ) in TARGETS.items():

            _path, _tree, function = (
                self.load_target(
                    relative,
                    qualname,
                )
            )


            parents = {}

            for parent in ast.walk(
                function
            ):
                for child in (
                    ast.iter_child_nodes(
                        parent
                    )
                ):
                    parents[child] = parent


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
                    == "check_process_returncode"
                    and len(
                        node.args
                    ) == 1
                    and isinstance(
                        node.args[0],
                        ast.Name,
                    )
                    and node.args[0].id
                    == "gzip2_proc"
                )
            ]


            self.assertTrue(
                checks,
                relative,
            )


            for call in checks:
                current = call
                protected = False

                while current in parents:
                    current = parents[
                        current
                    ]

                    if not isinstance(
                        current,
                        ast.If,
                    ):
                        continue

                    if (
                        isinstance(
                            current.test,
                            ast.Name,
                        )
                        and current.test.id
                        == "paired"
                    ):
                        protected = True
                        break


                self.assertTrue(
                    protected,
                    (
                        relative,
                        call.lineno,
                    ),
                )


    def test_target_modules_import_check_helper(
        self,
    ):
        for relative, (
            qualname,
            _expected_spawn,
            _expected_finalizers,
        ) in TARGETS.items():

            path, tree, _function = (
                self.load_target(
                    relative,
                    qualname,
                )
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
                        == "check_process_returncode"
                        for alias in node.names
                    )
                )
            ]

            self.assertEqual(
                len(imports),
                1,
                path.name,
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
