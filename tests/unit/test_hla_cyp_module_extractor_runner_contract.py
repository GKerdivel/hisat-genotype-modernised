"""Contract for the legacy module-level HLA extractor."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT
    / "etc"
    / "hisatgenotype_hla_cyp.py"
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


def keyword_value(call, name):
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value

    return None


def is_devnull_open(node):
    return (
        isinstance(node, ast.Call)
        and dotted_name(node.func)
        == "open"
        and node.args
        and isinstance(
            node.args[0],
            ast.Constant,
        )
        and node.args[0].value
        == "/dev/null"
    )


class HlaCypModuleExtractorRunnerTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(
            SOURCE.read_text(
                encoding="utf-8",
            ),
            filename=str(SOURCE),
        )

        cls.parents = {}

        for parent in ast.walk(
            cls.tree
        ):
            for child in ast.iter_child_nodes(
                parent
            ):
                cls.parents[child] = parent

    @classmethod
    def is_module_runtime(cls, node):
        current = node

        while current in cls.parents:
            current = cls.parents[current]

            if isinstance(
                current,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                    ast.Lambda,
                ),
            ):
                return False

        return True

    def execution_calls(self):
        return [
            node
            for node in ast.walk(
                self.tree
            )
            if isinstance(
                node,
                ast.Call,
            )
            and self.is_module_runtime(
                node
            )
            and node.args
            and isinstance(
                node.args[0],
                ast.Name,
            )
            and node.args[0].id
            == "extract_cmd"
            and dotted_name(node.func)
            in {
                "subprocess.Popen",
                "spawn_command",
            }
        ]

    def test_module_extractor_uses_spawn_command(
        self,
    ):
        calls = self.execution_calls()

        self.assertEqual(
            len(calls),
            1,
        )

        self.assertEqual(
            dotted_name(
                calls[0].func
            ),
            "spawn_command",
        )

    def test_stream_contract_is_preserved(
        self,
    ):
        call = self.execution_calls()[0]

        self.assertTrue(
            is_devnull_open(
                keyword_value(
                    call,
                    "stdout",
                )
            )
        )

        self.assertTrue(
            is_devnull_open(
                keyword_value(
                    call,
                    "stderr",
                )
            )
        )

        for name in (
            "stdin",
            "text",
            "universal_newlines",
        ):
            self.assertIsNone(
                keyword_value(
                    call,
                    name,
                )
            )

    def test_communicate_is_immediate(
        self,
    ):
        launch = self.execution_calls()[0]

        communicates = [
            node
            for node in ast.walk(
                self.tree
            )
            if isinstance(
                node,
                ast.Call,
            )
            and self.is_module_runtime(
                node
            )
            and dotted_name(
                node.func
            )
            == "proc.communicate"
            and node.lineno
            > launch.lineno
        ]

        self.assertTrue(
            communicates
        )

        communicate = min(
            communicates,
            key=lambda node: node.lineno,
        )

        self.assertEqual(
            communicate.lineno,
            launch.lineno + 1,
        )

    def test_backbone_check_follows_communicate(
        self,
    ):
        launch = self.execution_calls()[0]

        communicates = [
            node
            for node in ast.walk(
                self.tree
            )
            if isinstance(
                node,
                ast.Call,
            )
            and self.is_module_runtime(
                node
            )
            and dotted_name(
                node.func
            )
            == "proc.communicate"
            and node.lineno
            > launch.lineno
        ]

        communicate = min(
            communicates,
            key=lambda node: node.lineno,
        )

        checks = [
            node
            for node in ast.walk(
                self.tree
            )
            if isinstance(
                node,
                ast.Call,
            )
            and self.is_module_runtime(
                node
            )
            and dotted_name(
                node.func
            )
            == "os.path.exists"
            and node.args
            and isinstance(
                node.args[0],
                ast.Constant,
            )
            and node.args[0].value
            == "./Default-HLA/hla_backbone.fa"
            and node.lineno
            > communicate.lineno
        ]

        self.assertTrue(
            checks
        )

    def test_returncode_remains_unchecked(
        self,
    ):
        refs = [
            node
            for node in ast.walk(
                self.tree
            )
            if isinstance(
                node,
                ast.Attribute,
            )
            and self.is_module_runtime(
                node
            )
            and node.attr
            == "returncode"
            and dotted_name(
                node.value
            ) == "proc"
        ]

        self.assertEqual(
            refs,
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
