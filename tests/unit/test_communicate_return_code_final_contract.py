"""Final contract for phase 6.9C1 communicate hardening."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


RUNTIME_DIRS = (
    "etc",
    "hisatgenotype_modules",
    "hisatgenotype_tools",
)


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


def parents_for(tree):
    parents = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(
            parent
        ):
            parents[child] = parent

    return parents


def nearest_function(
    node,
    parents,
):
    current = node

    while current in parents:
        current = parents[current]

        if isinstance(
            current,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            return current.name

    return None


def assigned_spawn(node):
    if not isinstance(
        node,
        (
            ast.Assign,
            ast.AnnAssign,
        ),
    ):
        return None

    if isinstance(node, ast.Assign):
        if (
            len(node.targets) != 1
            or not isinstance(
                node.targets[0],
                ast.Name,
            )
        ):
            return None

        variable = (
            node.targets[0].id
        )
        value = node.value

    else:
        if not isinstance(
            node.target,
            ast.Name,
        ):
            return None

        variable = node.target.id
        value = node.value


    if not (
        isinstance(value, ast.Call)
        and dotted_name(
            value.func
        ) == "spawn_command"
    ):
        return None


    return variable


def communicate_owner(node):
    if not (
        isinstance(node, ast.Expr)
        and isinstance(
            node.value,
            ast.Call,
        )
        and isinstance(
            node.value.func,
            ast.Attribute,
        )
        and node.value.func.attr
        == "communicate"
        and isinstance(
            node.value.func.value,
            ast.Name,
        )
    ):
        return None

    return (
        node.value.func.value.id
    )


def check_owner(node):
    if not (
        isinstance(node, ast.Expr)
        and isinstance(
            node.value,
            ast.Call,
        )
        and isinstance(
            node.value.func,
            ast.Name,
        )
        and node.value.func.id
        == "check_process_returncode"
        and len(node.value.args) == 1
        and isinstance(
            node.value.args[0],
            ast.Name,
        )
    ):
        return None

    return node.value.args[0].id


class CommunicateReturnCodeFinalContractTests(
    unittest.TestCase
):
    def test_all_nonpipeline_communicate_processes_are_checked(
        self,
    ):
        checked_lifecycles = []

        for directory in RUNTIME_DIRS:
            for path in sorted(
                (ROOT / directory).rglob(
                    "*.py"
                )
            ):
                tree = ast.parse(
                    path.read_text(
                        encoding="utf-8",
                    ),
                    filename=str(path),
                )

                parents = parents_for(
                    tree
                )


                assignments = []

                communicates = []

                checks = []


                for node in ast.walk(tree):
                    variable = assigned_spawn(
                        node
                    )

                    if variable is not None:
                        assignments.append(
                            (
                                node.lineno,
                                nearest_function(
                                    node,
                                    parents,
                                ),
                                variable,
                            )
                        )


                    variable = communicate_owner(
                        node
                    )

                    if variable is not None:
                        communicates.append(
                            (
                                node.lineno,
                                nearest_function(
                                    node,
                                    parents,
                                ),
                                variable,
                            )
                        )


                    variable = check_owner(
                        node
                    )

                    if variable is not None:
                        checks.append(
                            (
                                node.lineno,
                                nearest_function(
                                    node,
                                    parents,
                                ),
                                variable,
                            )
                        )


                assignments.sort()
                communicates.sort()
                checks.sort()


                for (
                    spawn_line,
                    scope,
                    variable,
                ) in assignments:

                    later_spawns = [
                        line
                        for (
                            line,
                            other_scope,
                            other_variable,
                        ) in assignments
                        if (
                            other_scope == scope
                            and other_variable
                            == variable
                            and line > spawn_line
                        )
                    ]

                    boundary = (
                        min(later_spawns)
                        if later_spawns
                        else float("inf")
                    )


                    lifecycle_communicates = [
                        line
                        for (
                            line,
                            other_scope,
                            other_variable,
                        ) in communicates
                        if (
                            other_scope == scope
                            and other_variable
                            == variable
                            and spawn_line
                            < line
                            < boundary
                        )
                    ]


                    # Pipelines and stdout-only cases
                    # are intentionally outside C1.
                    if (
                        len(
                            lifecycle_communicates
                        )
                        != 1
                    ):
                        continue


                    communicate_line = (
                        lifecycle_communicates[0]
                    )


                    lifecycle_checks = [
                        line
                        for (
                            line,
                            other_scope,
                            other_variable,
                        ) in checks
                        if (
                            other_scope == scope
                            and other_variable
                            == variable
                            and communicate_line
                            < line
                            < boundary
                        )
                    ]


                    if lifecycle_checks:
                        self.assertEqual(
                            len(
                                lifecycle_checks
                            ),
                            1,
                            (
                                path.relative_to(
                                    ROOT
                                ).as_posix(),
                                spawn_line,
                                variable,
                            ),
                        )

                        checked_lifecycles.append(
                            (
                                path.relative_to(
                                    ROOT
                                ).as_posix(),
                                spawn_line,
                                communicate_line,
                                lifecycle_checks[0],
                                variable,
                            )
                        )


        self.assertEqual(
            len(checked_lifecycles),
            21,
            checked_lifecycles,
        )


    def test_exactly_21_communicate_checks_exist(
        self,
    ):
        observed = []

        for directory in RUNTIME_DIRS:
            for path in sorted(
                (ROOT / directory).rglob(
                    "*.py"
                )
            ):
                tree = ast.parse(
                    path.read_text(
                        encoding="utf-8",
                    ),
                    filename=str(path),
                )

                for parent in ast.walk(tree):
                    for _field, value in (
                        ast.iter_fields(parent)
                    ):
                        if not isinstance(
                            value,
                            list,
                        ):
                            continue

                        for index in range(
                            len(value) - 1
                        ):
                            first = value[index]
                            second = value[
                                index + 1
                            ]

                            if not (
                                isinstance(
                                    first,
                                    ast.Expr,
                                )
                                and isinstance(
                                    first.value,
                                    ast.Call,
                                )
                                and isinstance(
                                    first.value.func,
                                    ast.Attribute,
                                )
                                and first.value.func.attr
                                == "communicate"
                                and isinstance(
                                    first.value.func.value,
                                    ast.Name,
                                )
                            ):
                                continue

                            if not (
                                isinstance(
                                    second,
                                    ast.Expr,
                                )
                                and isinstance(
                                    second.value,
                                    ast.Call,
                                )
                                and isinstance(
                                    second.value.func,
                                    ast.Name,
                                )
                                and second.value.func.id
                                == "check_process_returncode"
                                and len(
                                    second.value.args
                                ) == 1
                                and isinstance(
                                    second.value.args[0],
                                    ast.Name,
                                )
                            ):
                                continue

                            communicate_owner = (
                                first.value.func.value.id
                            )

                            check_owner = (
                                second.value.args[0].id
                            )

                            if (
                                communicate_owner
                                == check_owner
                            ):
                                observed.append(
                                    (
                                        path.relative_to(
                                            ROOT
                                        ).as_posix(),
                                        first.lineno,
                                        communicate_owner,
                                    )
                                )

        self.assertEqual(
            len(observed),
            21,
            observed,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
