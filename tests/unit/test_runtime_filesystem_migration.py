"""Tests for dynamic runtime filesystem command migration."""

from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hisatgenotype_modules import (
    hisatgenotype_typing_common,
)


class RuntimeFilesystemMigrationTests(unittest.TestCase):
    """Preserve the intended mv and rm runtime behavior."""

    def test_directory_is_moved_into_existing_destination(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "hisatgenotype_db"
            destination = root / "indexes"

            source.mkdir()
            destination.mkdir()

            marker = source / "VERSION"
            marker.write_text(
                "test-version",
                encoding="utf-8",
            )

            result = (
                hisatgenotype_typing_common
                ._move_path_compat(
                    source,
                    destination,
                )
            )

            final_directory = (
                destination
                / "hisatgenotype_db"
            )

            self.assertTrue(result)
            self.assertFalse(source.exists())
            self.assertTrue(final_directory.is_dir())

            self.assertEqual(
                (
                    final_directory
                    / "VERSION"
                ).read_text(encoding="utf-8"),
                "test-version",
            )

    def test_directory_can_be_renamed_to_new_path(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "hisatgenotype_db"
            destination = root / "renamed-db"

            source.mkdir()

            result = (
                hisatgenotype_typing_common
                ._move_path_compat(
                    source,
                    destination,
                )
            )

            self.assertTrue(result)
            self.assertFalse(source.exists())
            self.assertTrue(destination.is_dir())

    def test_existing_database_destination_is_ignored(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            source = root / "hisatgenotype_db"
            destination = root / "indexes"
            existing = (
                destination
                / "hisatgenotype_db"
            )

            source.mkdir()
            existing.mkdir(parents=True)

            result = (
                hisatgenotype_typing_common
                ._move_path_compat(
                    source,
                    destination,
                )
            )

            self.assertFalse(result)
            self.assertTrue(source.is_dir())
            self.assertTrue(existing.is_dir())

    def test_missing_move_source_is_ignored(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-move-"
        ) as temporary_directory:
            root = Path(temporary_directory)

            result = (
                hisatgenotype_typing_common
                ._move_path_compat(
                    root / "missing",
                    root / "destination",
                )
            )

            self.assertFalse(result)

    def test_unsorted_file_is_removed(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-remove-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "sample.bam.unsorted"
            )

            target.write_text(
                "temporary",
                encoding="utf-8",
            )

            result = (
                hisatgenotype_typing_common
                ._remove_file_compat(target)
            )

            self.assertTrue(result)
            self.assertFalse(target.exists())

    def test_missing_unsorted_file_is_ignored(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-remove-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "missing.bam.unsorted"
            )

            result = (
                hisatgenotype_typing_common
                ._remove_file_compat(target)
            )

            self.assertFalse(result)

    def test_clone_uses_move_helper_after_git_clone(
        self,
    ) -> None:
        module = hisatgenotype_typing_common

        with tempfile.TemporaryDirectory(
            prefix="hisat-runtime-clone-"
        ) as temporary_directory:
            destination = Path(
                temporary_directory
            )

            with (
                mock.patch.object(
                    module,
                    "run_command",
                ) as system_call,
                mock.patch.object(
                    module,
                    "_move_path_compat",
                    return_value=True,
                ) as move_call,
            ):
                module.clone_hisatgenotype_database(
                    str(destination)
                )

            system_call.assert_called_once_with(
                [
                    "git",
                    "clone",
                    "https://github.com/"
                    "DaehwanKimLab/"
                    "hisatgenotype_db.git",
                ],
                check=False,
            )

            move_call.assert_called_once_with(
                "hisatgenotype_db",
                str(destination),
            )

    def test_targeted_shell_calls_are_absent(
        self,
    ) -> None:
        source_path = Path(
            hisatgenotype_typing_common.__file__
        )

        source = source_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        tree = ast.parse(source)

        old_calls = []
        helper_calls = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue

            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(
                    node.func.value,
                    ast.Name,
                )
                and node.func.value.id == "os"
                and node.func.attr == "system"
                and node.args
            ):
                argument = ast.unparse(
                    node.args[0]
                )

                if (
                    "hisatgenotype_db" in argument
                    and "mv " in argument
                ) or (
                    ".unsorted" in argument
                    and "rm " in argument
                ):
                    old_calls.append(argument)

            if (
                isinstance(node.func, ast.Name)
                and node.func.id in {
                    "_move_path_compat",
                    "_remove_file_compat",
                }
            ):
                helper_calls.append(
                    node.func.id
                )

        self.assertEqual(old_calls, [])

        self.assertEqual(
            helper_calls.count(
                "_move_path_compat"
            ),
            1,
        )

        self.assertEqual(
            helper_calls.count(
                "_remove_file_compat"
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
