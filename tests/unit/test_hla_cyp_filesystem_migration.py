"""Tests for the HLA/CYP filesystem command migration."""

from __future__ import annotations

import ast
import shutil
import tempfile
import unittest
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    SOURCE_ROOT
    / "etc"
    / "hisatgenotype_hla_cyp.py"
)


def load_filesystem_helpers():
    """Load only the two migrated helper functions."""

    source = SOURCE_FILE.read_text(
        encoding="utf-8",
        errors="replace",
    )

    tree = ast.parse(
        source,
        filename=str(SOURCE_FILE),
    )

    helper_names = {
        "_remove_file_compat",
        "_move_path_compat",
    }

    helpers = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name in helper_names
    ]

    if {
        node.name
        for node in helpers
    } != helper_names:
        raise AssertionError(
            "Expected filesystem helpers not found."
        )

    module = ast.Module(
        body=helpers,
        type_ignores=[],
    )

    namespace = {
        "Path": Path,
        "shutil": shutil,
    }

    exec(
        compile(
            module,
            filename=str(SOURCE_FILE),
            mode="exec",
        ),
        namespace,
    )

    return (
        namespace["_remove_file_compat"],
        namespace["_move_path_compat"],
    )


class HlaCypFilesystemMigrationTests(unittest.TestCase):
    """Preserve ignored rm and mv command behavior."""

    @classmethod
    def setUpClass(cls) -> None:
        (
            remove_file,
            move_path,
        ) = load_filesystem_helpers()

        cls.remove_file = staticmethod(remove_file)
        cls.move_path = staticmethod(move_path)

    def test_existing_file_is_removed(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-hla-cyp-remove-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "temporary.bam"
            )

            target.write_text(
                "temporary",
                encoding="utf-8",
            )

            result = self.remove_file(target)

            self.assertTrue(result)
            self.assertFalse(target.exists())

    def test_missing_file_failure_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-hla-cyp-remove-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "missing.bam"
            )

            result = self.remove_file(target)

            self.assertFalse(result)
            self.assertFalse(target.exists())

    def test_file_is_moved(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-hla-cyp-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "unsorted.bam"
            destination = root / "final.bam"

            source.write_text(
                "new-content",
                encoding="utf-8",
            )

            result = self.move_path(
                source,
                destination,
            )

            self.assertTrue(result)
            self.assertFalse(source.exists())

            self.assertEqual(
                destination.read_text(
                    encoding="utf-8"
                ),
                "new-content",
            )

    def test_existing_destination_is_replaced(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-hla-cyp-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "unsorted.bam"
            destination = root / "final.bam"

            source.write_text(
                "replacement",
                encoding="utf-8",
            )

            destination.write_text(
                "old-content",
                encoding="utf-8",
            )

            result = self.move_path(
                source,
                destination,
            )

            self.assertTrue(result)
            self.assertFalse(source.exists())

            self.assertEqual(
                destination.read_text(
                    encoding="utf-8"
                ),
                "replacement",
            )

    def test_missing_source_failure_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-hla-cyp-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "missing.bam"
            destination = root / "final.bam"

            result = self.move_path(
                source,
                destination,
            )

            self.assertFalse(result)
            self.assertFalse(destination.exists())

    def test_expected_calls_replace_os_system(self) -> None:
        source = SOURCE_FILE.read_text(
            encoding="utf-8",
            errors="replace",
        )

        tree = ast.parse(source)

        old_commands = []
        helper_calls = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue

            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "os"
                and node.func.attr == "system"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and node.args[0].value in {
                    "rm hla_input_unsorted.bam",
                    (
                        "mv hla_input_unsorted.bam "
                        "hla_input.bam"
                    ),
                }
            ):
                old_commands.append(
                    node.args[0].value
                )

            if (
                isinstance(node.func, ast.Name)
                and node.func.id in {
                    "_remove_file_compat",
                    "_move_path_compat",
                }
            ):
                helper_calls.append(
                    node.func.id
                )

        self.assertEqual(old_commands, [])

        self.assertEqual(
            helper_calls.count(
                "_remove_file_compat"
            ),
            1,
        )

        self.assertEqual(
            helper_calls.count(
                "_move_path_compat"
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
