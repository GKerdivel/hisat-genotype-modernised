"""Characterization tests for the modernized runtime package."""

from __future__ import annotations

import os
import subprocess
import sys
import sysconfig
import unittest
from importlib.metadata import version
from pathlib import Path


class RuntimeContractTests(unittest.TestCase):
    """Lock the currently validated packaging behavior."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.bin_directory = Path(sysconfig.get_path("scripts"))

        cls.environment = os.environ.copy()
        cls.environment.pop("PYTHONPATH", None)
        cls.environment.update(
            {
                "HOME": "/tmp",
                "LANG": "C.UTF-8",
                "LC_ALL": "C.UTF-8",
            }
        )

    def test_distribution_version(self) -> None:
        self.assertEqual(
            version("hisat-genotype"),
            "1.3.3",
        )

    def test_top_level_packages_import(self) -> None:
        import hisatgenotype_modules
        import hisatgenotype_tools

        self.assertIsNotNone(
            hisatgenotype_modules.__file__
        )
        self.assertIsNotNone(
            hisatgenotype_tools.__file__
        )

        self.assertEqual(
            hisatgenotype_modules.__version__,
            "1.3.3",
        )

    def test_core_modules_import(self) -> None:
        import hisatgenotype_modules.hisatgenotype_args
        import hisatgenotype_modules.hisatgenotype_assembly_graph
        import hisatgenotype_modules.hisatgenotype_typing_common
        import hisatgenotype_modules.hisatgenotype_typing_core
        import hisatgenotype_modules.hisatgenotype_typing_process

    def test_packaged_settings_are_available(self) -> None:
        from hisatgenotype_modules._settings import (
            SANITY_CHECK,
            SETTINGS,
        )

        self.assertIn(
            "sanity_check",
            SETTINGS,
        )

        self.assertEqual(
            SANITY_CHECK,
            SETTINGS["sanity_check"],
        )

    def test_packaged_versions_are_available(self) -> None:
        from hisatgenotype_modules._version import (
            HISAT2_RUNTIME_VERSION,
            LEGACY_RUNTIME_VERSION,
        )

        self.assertEqual(
            LEGACY_RUNTIME_VERSION.strip(),
            "1.3.2",
        )

        self.assertTrue(
            HISAT2_RUNTIME_VERSION.strip(),
            "The packaged HISAT2 version must not be empty.",
        )

    def test_main_command_help(self) -> None:
        command = (
            self.bin_directory
            / "hisatgenotype"
        )

        result = subprocess.run(
            [str(command), "--help"],
            capture_output=True,
            text=True,
            env=self.environment,
            cwd="/tmp",
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr,
        )

        self.assertTrue(
            result.stdout.strip(),
            "The main help output must not be empty.",
        )

    def test_toolkit_command_help(self) -> None:
        command = (
            self.bin_directory
            / "hisatgenotype-toolkit"
        )

        result = subprocess.run(
            [str(command), "--help"],
            capture_output=True,
            text=True,
            env=self.environment,
            cwd="/tmp",
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr,
        )

        self.assertIn(
            "HISAT-genotype Toolkit",
            result.stdout,
        )

    def test_toolkit_discovers_expected_tools(self) -> None:
        from hisatgenotype_modules.toolkit_cli import (
            _discover_tools,
        )

        tools = _discover_tools()

        self.assertEqual(
            len(tools),
            12,
        )

        self.assertIn(
            "parse-results",
            tools,
        )

    def test_parse_results_help(self) -> None:
        command = (
            self.bin_directory
            / "hisatgenotype-toolkit"
        )

        result = subprocess.run(
            [
                str(command),
                "parse-results",
                "--help",
            ],
            capture_output=True,
            text=True,
            env=self.environment,
            cwd="/tmp",
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
