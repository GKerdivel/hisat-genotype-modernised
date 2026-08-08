"""Contracts for wildcard shell cleanup migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TARGETS = {
    (
        ROOT
        / "etc"
        / "hisatgenotype_hla_cyp.py"
    ): (
        "genotyping",
        "base_fname",
    ),
    (
        ROOT
        / "hisatgenotype_modules"
        / "hisatgenotype_typing_core.py"
    ): (
        "typing",
        "alignment_fname",
    ),
}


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


def find_function(tree, name):
    result = [
        node
        for node in ast.walk(tree)
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
        and node.name == name
    ]

    if len(result) != 1:
        raise AssertionError(
            (
                f"Expected one function {name}, "
                f"found {len(result)}"
            )
        )

    return result[0]


class WildcardRemoveMigrationTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.data = {}

        for path, (
            function_name,
            variable,
        ) in TARGETS.items():
            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            function = find_function(
                tree,
                function_name,
            )

            cls.data[path] = (
                tree,
                function,
                variable,
            )

    def test_glob_is_imported(self):
        for path, (
            tree,
            _,
            _,
        ) in self.data.items():
            imported = False

            for node in tree.body:
                if not isinstance(
                    node,
                    ast.Import,
                ):
                    continue

                if any(
                    alias.name == "glob"
                    for alias in node.names
                ):
                    imported = True

            self.assertTrue(
                imported,
                path,
            )

    def test_historical_rm_shell_is_absent(
        self,
    ):
        for path, (
            _,
            function,
            variable,
        ) in self.data.items():
            found = []

            for node in ast.walk(
                function
            ):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                if dotted_name(
                    node.func
                ) != "os.system":
                    continue

                rendered = ast.unparse(
                    node
                )

                if (
                    "rm %s*" in rendered
                    and variable in rendered
                ):
                    found.append(
                        node.lineno
                    )

            self.assertEqual(
                found,
                [],
                path,
            )

    def test_prefix_glob_is_explicit(
        self,
    ):
        for path, (
            _,
            function,
            variable,
        ) in self.data.items():
            found = []

            for node in ast.walk(
                function
            ):
                if not isinstance(
                    node,
                    ast.Call,
                ):
                    continue

                if dotted_name(
                    node.func
                ) != "glob.glob":
                    continue

                rendered = ast.unparse(
                    node
                )

                if (
                    "%s*" in rendered
                    and variable in rendered
                ):
                    found.append(node)

            self.assertEqual(
                len(found),
                1,
                path,
            )

    def test_matching_paths_use_os_remove(
        self,
    ):
        for path, (
            _,
            function,
            _,
        ) in self.data.items():
            calls = [
                node
                for node in ast.walk(
                    function
                )
                if isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == "os.remove"
                and len(node.args) == 1
                and isinstance(
                    node.args[0],
                    ast.Name,
                )
                and node.args[0].id
                == "_cleanup_path"
            ]

            self.assertEqual(
                len(calls),
                1,
                path,
            )

    def test_remove_errors_are_ignored(
        self,
    ):
        for path, (
            _,
            function,
            _,
        ) in self.data.items():
            handlers = []

            for node in ast.walk(
                function
            ):
                if not isinstance(
                    node,
                    ast.ExceptHandler,
                ):
                    continue

                if (
                    isinstance(
                        node.type,
                        ast.Name,
                    )
                    and node.type.id
                    == "OSError"
                    and len(node.body) == 1
                    and isinstance(
                        node.body[0],
                        ast.Pass,
                    )
                ):
                    handlers.append(node)

            self.assertGreaterEqual(
                len(handlers),
                1,
                path,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
