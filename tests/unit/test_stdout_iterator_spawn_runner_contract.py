"""Contract for stdout-iterator Popen migration."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


# path -> scope, variable, command, expected count, text
EXPECTED = {
    ROOT / "etc/extract_Omixon_HLA.py": [
        ("<module>", "proc", "view_cmd", 1, False),
    ],

    ROOT / "etc/hisatgenotype_hla_cyp.py": [
        ("HLA_typing", "alignview_proc", "alignview_cmd", 1, False),
    ],

    ROOT / "etc/integraton_test.py": [
        ("test_basic", "proc", "script", 1, True),
        ("test_assembly", "proc", "script", 1, True),
    ],

    ROOT / "hisatgenotype_modules/hisatgenotype_typing_common.py": [
        ("get_mpileup", "proc", "alignview_cmd", 1, True),
    ],

    ROOT / "hisatgenotype_modules/hisatgenotype_typing_core.py": [
        ("typing", "alignview_proc", "alignview_cmd", 1, True),
        ("read_backbone_alleles", "proc", "seq_extract_cmd", 1, True),
    ],

    ROOT / "hisatgenotype_modules/hisatgenotype_typing_process.py": [
        ("extract_vars", "extract_seq_proc", "extract_seq_cmd", 2, True),
        ("work", "align_proc", "aligner_cmd", 1, True),
    ],

    ROOT / "hisatgenotype_tools/hisatgenotype_convert_codis.py": [
        ("align_seq", "align_proc", "aligner_cmd", 1, True),
        ("get_flanking_seqs", "extract_seq_proc", "extract_seq_cmd", 2, True),
    ],

    ROOT / "hisatgenotype_tools/hisatgenotype_extract_codis_data.py": [
        ("get_html", "proc", "download_cmd", 1, True),
    ],

    ROOT / "hisatgenotype_tools/hisatgenotype_extract_cyp_data.py": [
        ("get_html", "proc", "download_cmd", 1, False),
    ],

    ROOT / "hisatgenotype_tools/hisatgenotype_locus_samples.py": [
        ("worker", "proc", "test_hla_cmd", 1, True),
    ],
}


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr

    return ""


def parents_for(tree):
    parents = {}

    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent

    return parents


def assigned_name(call, parents):
    parent = parents.get(call)

    if (
        isinstance(parent, ast.Assign)
        and len(parent.targets) == 1
        and isinstance(parent.targets[0], ast.Name)
    ):
        return parent.targets[0].id

    return ""


def command_name(call):
    if (
        call.args
        and isinstance(call.args[0], ast.Name)
    ):
        return call.args[0].id

    return ""


def scope_name(call, parents):
    current = call

    while current in parents:
        current = parents[current]

        if isinstance(
            current,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            return current.name

    return "<module>"


class StdoutIteratorRunnerTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.data = {}

        for path in EXPECTED:
            tree = ast.parse(
                path.read_text(encoding="utf-8"),
                filename=str(path),
            )

            cls.data[path] = (
                tree,
                parents_for(tree),
            )

    def matching_calls(
        self,
        path,
        api,
        scope,
        variable,
        command,
    ):
        tree, parents = self.data[path]

        return [
            node
            for node in ast.walk(tree)
            if (
                isinstance(node, ast.Call)
                and dotted_name(node.func) == api
                and scope_name(node, parents) == scope
                and assigned_name(node, parents) == variable
                and command_name(node) == command
            )
        ]

    def test_exact_sixteen_sites_use_spawn_command(self):
        total = 0

        for path, specs in EXPECTED.items():
            for (
                scope,
                variable,
                command,
                count,
                _text,
            ) in specs:

                calls = self.matching_calls(
                    path,
                    "spawn_command",
                    scope,
                    variable,
                    command,
                )

                self.assertEqual(
                    len(calls),
                    count,
                    (
                        f"{path.name}:"
                        f"{scope}:"
                        f"{variable}:"
                        f"{command}"
                    ),
                )

                total += len(calls)

        self.assertEqual(total, 16)

    def test_targeted_direct_popen_sites_are_gone(self):
        for path, specs in EXPECTED.items():
            for (
                scope,
                variable,
                command,
                _count,
                _text,
            ) in specs:

                self.assertEqual(
                    self.matching_calls(
                        path,
                        "subprocess.Popen",
                        scope,
                        variable,
                        command,
                    ),
                    [],
                )

    def test_stdout_pipe_is_preserved(self):
        for path, specs in EXPECTED.items():
            for (
                scope,
                variable,
                command,
                _count,
                _text,
            ) in specs:

                for call in self.matching_calls(
                    path,
                    "spawn_command",
                    scope,
                    variable,
                    command,
                ):
                    keywords = {
                        kw.arg: kw.value
                        for kw in call.keywords
                        if kw.arg
                    }

                    self.assertIn(
                        "stdout",
                        keywords,
                    )

                    self.assertEqual(
                        dotted_name(
                            keywords["stdout"]
                        ),
                        "subprocess.PIPE",
                    )

    def test_text_mode_is_preserved(self):
        for path, specs in EXPECTED.items():
            for (
                scope,
                variable,
                command,
                _count,
                expected_text,
            ) in specs:

                for call in self.matching_calls(
                    path,
                    "spawn_command",
                    scope,
                    variable,
                    command,
                ):
                    keywords = {
                        kw.arg: kw.value
                        for kw in call.keywords
                        if kw.arg
                    }

                    self.assertNotIn(
                        "universal_newlines",
                        keywords,
                    )

                    if expected_text:
                        self.assertIn(
                            "text",
                            keywords,
                        )

                        self.assertIs(
                            ast.literal_eval(
                                keywords["text"]
                            ),
                            True,
                        )
                    else:
                        self.assertNotIn(
                            "text",
                            keywords,
                        )

    def test_stdout_iteration_remains(self):
        total = 0

        for path, specs in EXPECTED.items():
            tree, _parents = self.data[path]

            variables = {
                variable
                for (
                    _scope,
                    variable,
                    _command,
                    _count,
                    _text,
                ) in specs
            }

            loops = [
                node
                for node in ast.walk(tree)
                if (
                    isinstance(node, ast.For)
                    and isinstance(
                        node.iter,
                        ast.Attribute,
                    )
                    and node.iter.attr == "stdout"
                    and isinstance(
                        node.iter.value,
                        ast.Name,
                    )
                    and node.iter.value.id
                    in variables
                )
            ]

            total += len(loops)

        self.assertGreaterEqual(
            total,
            16,
        )

    def test_no_shell_option_is_added(self):
        for path, specs in EXPECTED.items():
            for (
                scope,
                variable,
                command,
                _count,
                _text,
            ) in specs:

                for call in self.matching_calls(
                    path,
                    "spawn_command",
                    scope,
                    variable,
                    command,
                ):
                    self.assertNotIn(
                        "shell",
                        {
                            kw.arg
                            for kw in call.keywords
                        },
                    )

    def test_no_returncode_check_added(self):
        process_names = {
            variable
            for specs in EXPECTED.values()
            for (
                _scope,
                variable,
                _command,
                _count,
                _text,
            ) in specs
        }

        for path, (tree, _parents) in self.data.items():
            reads = [
                node
                for node in ast.walk(tree)
                if (
                    isinstance(node, ast.Attribute)
                    and node.attr == "returncode"
                    and isinstance(
                        node.value,
                        ast.Name,
                    )
                    and node.value.id
                    in process_names
                )
            ]

            self.assertEqual(
                reads,
                [],
                path.name,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
