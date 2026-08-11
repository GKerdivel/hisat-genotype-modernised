"""Contract for the seven Popen pipeline migrations."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


EXPECTED = {
    ROOT / "etc"
    / "hisatgenotype_hla_cyp.py": [
        (
            "align_reads",
            "align_proc",
            "aligner_cmd",
            False,
            None,
        ),
        (
            "align_reads",
            "sambam_proc",
            "sambam_cmd",
            False,
            "align_proc.stdout",
        ),
        (
            "HLA_typing",
            "bamview_proc",
            "alignview_cmd",
            False,
            None,
        ),
        (
            "HLA_typing",
            "alignview_proc",
            "sort_read_cmd",
            False,
            "bamview_proc.stdout",
        ),
    ],

    ROOT / "hisatgenotype_modules"
    / "_legacy_cli.py": [
        (
            "reads_from_bam",
            "bamview_proc",
            "bamview_cmd",
            False,
            None,
        ),
        (
            "reads_from_bam",
            "alignview_proc",
            "sort_read_cmd",
            False,
            "bamview_proc.stdout",
        ),
    ],

    ROOT / "hisatgenotype_modules"
    / "hisatgenotype_typing_common.py": [
        (
            "get_pair_interdist",
            "bamview_proc",
            "alignview_cmd",
            True,
            None,
        ),
        (
            "get_pair_interdist",
            "alignview_proc",
            "sort_read_cmd",
            True,
            "bamview_proc.stdout",
        ),
    ],

    ROOT / "hisatgenotype_modules"
    / "hisatgenotype_typing_core.py": [
        (
            "typing",
            "bamview_proc",
            "alignview_cmd",
            True,
            None,
        ),
        (
            "typing",
            "alignview_proc",
            "sort_read_cmd",
            True,
            "bamview_proc.stdout",
        ),
    ],

    ROOT / "hisatgenotype_tools"
    / "hisatgenotype_legacy.py": [
        (
            "align_reads",
            "align_proc",
            "aligner_cmd",
            True,
            None,
        ),
        (
            "align_reads",
            "sambam_proc",
            "sambam_cmd",
            False,
            "align_proc.stdout",
        ),
        (
            "extract_reads",
            "bamview_proc",
            "bamview_cmd",
            False,
            None,
        ),
        (
            "extract_reads",
            "alignview_proc",
            "sort_read_cmd",
            True,
            "bamview_proc.stdout",
        ),
    ],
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


def first_arg_name(call):
    if (
        call.args
        and isinstance(
            call.args[0],
            ast.Name,
        )
    ):
        return call.args[0].id

    return ""


def enclosing_function(call, parents):
    current = call

    while current in parents:
        current = parents[current]

        if isinstance(
            current,
            ast.FunctionDef,
        ):
            return current.name

    return "<module>"


class PopenPipelineRunnerTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.data = {}

        for path in EXPECTED:
            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            parents = {}

            for parent in ast.walk(tree):
                for child in (
                    ast.iter_child_nodes(
                        parent
                    )
                ):
                    parents[child] = parent

            cls.data[path] = (
                tree,
                parents,
            )

    def matching_calls(
        self,
        path,
        api,
        function,
        variable,
        command,
    ):
        tree, parents = (
            self.data[path]
        )

        return [
            node
            for node in ast.walk(tree)
            if (
                isinstance(
                    node,
                    ast.Call,
                )
                and dotted_name(
                    node.func
                ) == api
                and enclosing_function(
                    node,
                    parents,
                ) == function
                and assigned_name(
                    node,
                    parents,
                ) == variable
                and first_arg_name(
                    node
                ) == command
            )
        ]

    def test_exact_fourteen_sites_use_runner(
        self,
    ):
        total = 0

        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                _text,
                _stdin,
            ) in specs:
                calls = self.matching_calls(
                    path,
                    "spawn_command",
                    function,
                    variable,
                    command,
                )

                self.assertEqual(
                    len(calls),
                    1,
                    (
                        f"{path.name}:"
                        f"{function}:"
                        f"{variable}:"
                        f"{command}"
                    ),
                )

                total += 1

        self.assertEqual(
            total,
            14,
        )

    def test_targeted_direct_popen_sites_are_gone(
        self,
    ):
        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                _text,
                _stdin,
            ) in specs:
                calls = self.matching_calls(
                    path,
                    "subprocess.Popen",
                    function,
                    variable,
                    command,
                )

                self.assertEqual(
                    calls,
                    [],
                    (
                        f"{path.name}:"
                        f"{function}:"
                        f"{variable}:"
                        f"{command}"
                    ),
                )

    def test_pipe_wiring_is_preserved(
        self,
    ):
        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                _text,
                expected_stdin,
            ) in specs:
                call = self.matching_calls(
                    path,
                    "spawn_command",
                    function,
                    variable,
                    command,
                )[0]

                keywords = {
                    kw.arg: kw.value
                    for kw in call.keywords
                    if kw.arg
                }

                if expected_stdin is None:
                    self.assertNotIn(
                        "stdin",
                        keywords,
                    )
                else:
                    self.assertIn(
                        "stdin",
                        keywords,
                    )

                    self.assertEqual(
                        ast.unparse(
                            keywords["stdin"]
                        ),
                        expected_stdin,
                    )

    def test_text_mode_is_preserved(
        self,
    ):
        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                expected_text,
                _stdin,
            ) in specs:
                call = self.matching_calls(
                    path,
                    "spawn_command",
                    function,
                    variable,
                    command,
                )[0]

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

    def test_no_shell_option_is_added(
        self,
    ):
        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                _text,
                _stdin,
            ) in specs:
                call = self.matching_calls(
                    path,
                    "spawn_command",
                    function,
                    variable,
                    command,
                )[0]

                self.assertNotIn(
                    "shell",
                    {
                        kw.arg
                        for kw in call.keywords
                    },
                )

    def test_pipeline_stdout_contract_is_preserved(
        self,
    ):
        for path, specs in (
            EXPECTED.items()
        ):
            for (
                function,
                variable,
                command,
                _text,
                expected_stdin,
            ) in specs:
                call = self.matching_calls(
                    path,
                    "spawn_command",
                    function,
                    variable,
                    command,
                )[0]

                keywords = {
                    kw.arg: kw.value
                    for kw in call.keywords
                    if kw.arg
                }

                # Les producers ont toujours
                # stdout=subprocess.PIPE.
                if expected_stdin is None:
                    self.assertEqual(
                        dotted_name(
                            keywords[
                                "stdout"
                            ]
                        ),
                        "subprocess.PIPE",
                    )

    def test_pipeline_lifecycle_is_fully_hardened(
        self,
    ):
        from pathlib import Path

        root = (
            Path(__file__)
            .resolve()
            .parents[2]
        )

        pipelines = (
            (
                "etc/hisatgenotype_hla_cyp.py",
                "align_reads",
                "align_proc",
                "sambam_proc",
            ),
            (
                "etc/hisatgenotype_hla_cyp.py",
                "HLA_typing",
                "bamview_proc",
                "alignview_proc",
            ),
            (
                "hisatgenotype_modules/"
                "_legacy_cli.py",
                "reads_from_bam",
                "bamview_proc",
                "alignview_proc",
            ),
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_common.py",
                "align_reads",
                "align_proc",
                "sambam_proc",
            ),
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_common.py",
                "get_pair_interdist",
                "bamview_proc",
                "alignview_proc",
            ),
            (
                "hisatgenotype_modules/"
                "hisatgenotype_typing_core.py",
                "typing",
                "bamview_proc",
                "alignview_proc",
            ),
            (
                "hisatgenotype_tools/"
                "hisatgenotype_legacy.py",
                "align_reads",
                "align_proc",
                "sambam_proc",
            ),
            (
                "hisatgenotype_tools/"
                "hisatgenotype_legacy.py",
                "extract_reads",
                "bamview_proc",
                "alignview_proc",
            ),
        )

        def function_for(
            relative,
            function_name,
        ):
            path = root / relative

            tree = ast.parse(
                path.read_text(
                    encoding="utf-8",
                ),
                filename=str(path),
            )

            found = [
                node
                for node in tree.body
                if (
                    isinstance(
                        node,
                        ast.FunctionDef,
                    )
                    and node.name
                    == function_name
                )
            ]

            self.assertEqual(
                len(found),
                1,
                (
                    relative,
                    function_name,
                ),
            )

            return found[0]

        for (
            relative,
            function_name,
            producer,
            consumer,
        ) in pipelines:

            function = function_for(
                relative,
                function_name,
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

            self.assertEqual(
                len(checks),
                1,
                (
                    relative,
                    function_name,
                    producer,
                    consumer,
                ),
            )

    def test_return_codes_remain_unchecked(
        self,
    ):
        process_names = {
            variable
            for specs in EXPECTED.values()
            for (
                _function,
                variable,
                _command,
                _text,
                _stdin,
            ) in specs
        }

        for path, (
            tree,
            _parents,
        ) in self.data.items():
            reads = [
                node
                for node in ast.walk(tree)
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
                    in process_names
                )
            ]

            self.assertEqual(
                reads,
                [],
                path.name,
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
