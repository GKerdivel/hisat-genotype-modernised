"""Tests for the first external-command filesystem migration."""

from __future__ import annotations

import ast
import inspect
import tempfile
import unittest
from pathlib import Path

from hisatgenotype_tools import (
    hisatgenotype_extract_cyp_data,
)


class CypFilesystemMigrationTests(unittest.TestCase):
    """Characterize the replacement of ignored mkdir shell calls."""

    def test_missing_directory_is_created(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-cyp-mkdir-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "new-directory"
            )

            result = (
                hisatgenotype_extract_cyp_data
                ._mkdir_compat(target)
            )

            self.assertTrue(result)
            self.assertTrue(target.is_dir())

    def test_existing_directory_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-cyp-mkdir-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "existing-directory"
            )

            target.mkdir()

            result = (
                hisatgenotype_extract_cyp_data
                ._mkdir_compat(target)
            )

            self.assertFalse(result)
            self.assertTrue(target.is_dir())

    def test_existing_file_failure_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="hisat-cyp-mkdir-"
        ) as temporary_directory:
            target = (
                Path(temporary_directory)
                / "existing-file"
            )

            target.write_text(
                "unchanged",
                encoding="utf-8",
            )

            result = (
                hisatgenotype_extract_cyp_data
                ._mkdir_compat(target)
            )

            self.assertFalse(result)

            self.assertEqual(
                target.read_text(encoding="utf-8"),
                "unchanged",
            )

    def test_expected_directories_use_compat_helper(
        self,
    ) -> None:
        source = inspect.getsource(
            hisatgenotype_extract_cyp_data
        )

        tree = ast.parse(source)

        legacy_mkdir_calls = []
        compatibility_targets = []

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
                and node.args[0].value.startswith(
                    "mkdir "
                )
            ):
                legacy_mkdir_calls.append(
                    node.lineno
                )

            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "_mkdir_compat"
                and len(node.args) == 1
                and isinstance(
                    node.args[0],
                    ast.Constant,
                )
                and isinstance(
                    node.args[0].value,
                    str,
                )
            ):
                compatibility_targets.append(
                    node.args[0].value
                )

        self.assertEqual(
            legacy_mkdir_calls,
            [],
        )

        self.assertEqual(
            set(compatibility_targets),
            {
                "cyp_var_files",
                "cyp_msf",
                "gen_fasta",
            },
        )

        self.assertEqual(
            len(compatibility_targets),
            3,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
