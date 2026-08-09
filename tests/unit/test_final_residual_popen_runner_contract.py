"""Contract for the final residual runtime Popen migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TARGET = (
    ROOT
    / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py"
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


def parents_for(tree):
    parents = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(
            parent
        ):
            parents[child] = parent

    return parents


def assigned_name(call, parents):
    parent = parents.get(call)

    if (
        isinstance(parent, ast.Assign)
        and len(parent.targets) == 1
        and isinstance(
            parent.targets[0],
            ast.Name,
        )
    ):
        return parent.targets[0].id

    return ""


class FinalResidualPopenTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(
            TARGET.read_text(
                encoding="utf-8",
            ),
            filename=str(TARGET),
        )

        cls.parents = parents_for(
            cls.tree
        )

        functions = [
            node
            for node in cls.tree.body
            if (
                isinstance(
                    node,
                    ast.FunctionDef,
                )
                and node.name
                == "align_reads"
            )
        ]

        assert len(functions) == 1

        cls.function = functions[0]

    def target_calls(self, api):
        result = []

        for node in ast.walk(
            self.function
        ):
            if not (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == api
                and assigned_name(
                    node,
                    self.parents,
                ) == "align_proc"
                and node.args
                and isinstance(
                    node.args[0],
                    ast.Name,
                )
                and node.args[0].id
                == "aligner_cmd"
            ):
                continue

            result.append(node)

        return result

    def test_final_site_uses_spawn_command(
        self,
    ):
        calls = self.target_calls(
            "spawn_command"
        )

        self.assertEqual(
            len(calls),
            1,
        )

    def test_direct_popen_is_gone(
        self,
    ):
        self.assertEqual(
            self.target_calls(
                "subprocess.Popen"
            ),
            [],
        )

    def test_text_and_stdout_contract(
        self,
    ):
        call = self.target_calls(
            "spawn_command"
        )[0]

        keywords = {
            kw.arg: kw.value
            for kw in call.keywords
            if kw.arg
        }

        self.assertEqual(
            dotted_name(
                keywords["stdout"]
            ),
            "subprocess.PIPE",
        )

        self.assertNotIn(
            "universal_newlines",
            keywords,
        )

        self.assertIs(
            ast.literal_eval(
                keywords["text"]
            ),
            True,
        )

    def test_existing_downstream_pipe_is_preserved(
        self,
    ):
        matches = []

        for node in ast.walk(
            self.function
        ):
            if not (
                isinstance(node, ast.Call)
                and dotted_name(
                    node.func
                ) == "spawn_command"
            ):
                continue

            stdin = next(
                (
                    kw.value
                    for kw in node.keywords
                    if kw.arg == "stdin"
                ),
                None,
            )

            if (
                isinstance(
                    stdin,
                    ast.Attribute,
                )
                and stdin.attr
                == "stdout"
                and isinstance(
                    stdin.value,
                    ast.Name,
                )
                and stdin.value.id
                == "align_proc"
            ):
                matches.append(node)

        self.assertEqual(
            len(matches),
            1,
        )

    def test_return_code_remains_unchecked(
        self,
    ):
        reads = [
            node
            for node in ast.walk(
                self.function
            )
            if (
                isinstance(
                    node,
                    ast.Attribute,
                )
                and node.attr
                == "returncode"
                and isinstance(
                    node.value,
                    ast.Name,
                )
                and node.value.id
                == "align_proc"
            )
        ]

        self.assertEqual(
            reads,
            [],
        )

    def test_no_shell_option_added(
        self,
    ):
        call = self.target_calls(
            "spawn_command"
        )[0]

        self.assertNotIn(
            "shell",
            {
                kw.arg
                for kw in call.keywords
            },
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
