"""Tests for lazy loading of the optional openpyxl dependency."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import textwrap
import unittest
from unittest import mock

from hisatgenotype_tools import (
    hisatgenotype_convert_codis,
)


IMPORT_SCRIPT = textwrap.dedent(
    """
    import sys

    import hisatgenotype_tools.hisatgenotype_convert_codis

    assert "openpyxl" not in sys.modules
    """
)


class LazyOpenpyxlTests(unittest.TestCase):
    """Keep openpyxl optional until spreadsheet work begins."""

    def test_module_import_does_not_import_openpyxl(
        self,
    ) -> None:
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"

        result = subprocess.run(
            [
                sys.executable,
                "-c",
                IMPORT_SCRIPT,
            ],
            cwd="/tmp",
            env=environment,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=(
                f"stdout:\n{result.stdout}\n"
                f"stderr:\n{result.stderr}"
            ),
        )

        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_dependency_is_imported_only_once(
        self,
    ) -> None:
        module = hisatgenotype_convert_codis
        previous_module = module._OPENPYXL_MODULE
        sentinel_module = object()

        try:
            module._OPENPYXL_MODULE = None

            with mock.patch.object(
                module.importlib,
                "import_module",
                return_value=sentinel_module,
            ) as importer:
                first = module._require_openpyxl()
                second = module._require_openpyxl()

            self.assertIs(first, sentinel_module)
            self.assertIs(second, sentinel_module)

            importer.assert_called_once_with(
                "openpyxl"
            )
        finally:
            module._OPENPYXL_MODULE = previous_module

    def test_missing_dependency_preserves_cli_error(
        self,
    ) -> None:
        module = hisatgenotype_convert_codis
        previous_module = module._OPENPYXL_MODULE
        stderr = io.StringIO()

        try:
            module._OPENPYXL_MODULE = None

            with (
                mock.patch.object(
                    module.importlib,
                    "import_module",
                    side_effect=ImportError(
                        "No module named openpyxl"
                    ),
                ),
                contextlib.redirect_stderr(stderr),
                self.assertRaises(SystemExit) as raised,
            ):
                module._require_openpyxl()

            self.assertEqual(
                raised.exception.code,
                1,
            )

            self.assertIn(
                "please install openpyxl",
                stderr.getvalue(),
            )
        finally:
            module._OPENPYXL_MODULE = previous_module


if __name__ == "__main__":
    unittest.main(verbosity=2)
