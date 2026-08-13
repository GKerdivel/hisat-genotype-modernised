"""Contracts for manual lock lifecycle hardening."""

from __future__ import annotations

import ast
from pathlib import Path
import unittest
from unittest import mock

from hisatgenotype_modules import (
    hisatgenotype_typing_common
    as typing_common
)


ROOT = Path(__file__).resolve().parents[2]

FILES = (
    ROOT
    / "hisatgenotype_modules"
    / "_legacy_cli.py",

    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py",

    ROOT
    / "hisatgenotype_tools"
    / "hisatgenotype_locus_samples.py",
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


def parent_map(tree):
    result = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(
            parent
        ):
            result[child] = parent

    return result


def protected_by_finally(
    node,
    parents,
):
    current = node

    while current in parents:

        child = current
        current = parents[current]

        if not isinstance(
            current,
            ast.Try,
        ):
            continue

        for stmt in current.finalbody:

            if child is stmt:
                return True

            if child in set(
                ast.walk(stmt)
            ):
                return True

    return False


class LockHardeningContractTests(
    unittest.TestCase
):

    def test_exactly_seven_lock_pairs_remain(
        self,
    ):
        acquires = 0
        releases = 0

        for path in FILES:

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            for node in ast.walk(tree):

                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                name = dotted_name(
                    node.func
                )

                if name.endswith(
                    ".acquire"
                ):
                    acquires += 1

                elif name.endswith(
                    ".release"
                ):
                    releases += 1


        self.assertEqual(
            acquires,
            7,
        )

        self.assertEqual(
            releases,
            7,
        )


    def test_every_release_is_under_finally(
        self,
    ):
        releases = []

        for path in FILES:

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            parents = parent_map(
                tree
            )

            for node in ast.walk(tree):

                if not (
                    isinstance(
                        node,
                        ast.Call,
                    )
                    and dotted_name(
                        node.func
                    ).endswith(
                        ".release"
                    )
                ):
                    continue

                releases.append(
                    (
                        path,
                        node.lineno,
                    )
                )

                self.assertTrue(
                    protected_by_finally(
                        node,
                        parents,
                    ),
                    msg=(
                        f"{path}:"
                        f"{node.lineno} "
                        "release hors finally"
                    ),
                )


        self.assertEqual(
            len(releases),
            7,
        )


    def test_locking_decorator_releases_on_worker_exception(
        self,
    ):
        events = []


        class FakeLock:

            def acquire(self):
                events.append(
                    "acquire"
                )


            def release(self):
                events.append(
                    "release"
                )


        fake_lock = FakeLock()


        def failing_function():
            events.append(
                "function"
            )

            raise RuntimeError(
                "worker failure"
            )


        with mock.patch.object(
            typing_common,
            "lock",
            fake_lock,
            create=True,
        ):

            wrapped = (
                typing_common.locking(
                    failing_function
                )
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "worker failure",
            ):
                wrapped()


        self.assertEqual(
            events,
            [
                "acquire",
                "function",
                "release",
            ],
        )


    def test_locking_decorator_does_not_release_failed_acquire(
        self,
    ):
        events = []


        class FakeLock:

            def acquire(self):
                events.append(
                    "acquire"
                )

                raise RuntimeError(
                    "cannot acquire"
                )


            def release(self):
                events.append(
                    "release"
                )


        def function():
            events.append(
                "function"
            )


        with mock.patch.object(
            typing_common,
            "lock",
            FakeLock(),
            create=True,
        ):

            wrapped = (
                typing_common.locking(
                    function
                )
            )

            wrapped()


        self.assertEqual(
            events,
            [
                "acquire",
                "function",
            ],
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
