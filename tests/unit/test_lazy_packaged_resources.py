"""Tests for lazy loading of packaged settings and versions."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest


LAZY_LOADING_SCRIPT = textwrap.dedent(
    r"""
    import importlib
    import json
    import pkgutil


    calls = []
    original_get_data = pkgutil.get_data


    def tracking_get_data(package, resource):
        calls.append([package, resource])

        return original_get_data(
            package,
            resource,
        )


    pkgutil.get_data = tracking_get_data

    settings_module = importlib.import_module(
        "hisatgenotype_modules._settings"
    )

    version_module = importlib.import_module(
        "hisatgenotype_modules._version"
    )

    calls_after_import = list(calls)

    settings = settings_module.SETTINGS
    calls_after_settings = list(calls)

    same_settings = (
        settings_module.SETTINGS is settings
    )

    sanity_check = settings_module.SANITY_CHECK
    calls_after_sanity_check = list(calls)

    legacy_version = (
        version_module.LEGACY_RUNTIME_VERSION
    )

    calls_after_legacy_version = list(calls)

    same_legacy_version = (
        version_module.LEGACY_RUNTIME_VERSION
        is legacy_version
    )

    hisat2_version = (
        version_module.HISAT2_RUNTIME_VERSION
    )

    calls_after_hisat2_version = list(calls)

    payload = {
        "calls_after_import": calls_after_import,
        "calls_after_settings": calls_after_settings,
        "calls_after_sanity_check":
            calls_after_sanity_check,
        "calls_after_legacy_version":
            calls_after_legacy_version,
        "calls_after_hisat2_version":
            calls_after_hisat2_version,
        "same_settings": same_settings,
        "same_legacy_version": same_legacy_version,
        "sanity_check": sanity_check,
        "settings_sanity_check":
            settings["sanity_check"],
        "legacy_version": legacy_version,
        "hisat2_version": hisat2_version,
    }

    print(
        json.dumps(
            payload,
            sort_keys=True,
        )
    )
    """
)


FROM_IMPORT_SCRIPT = textwrap.dedent(
    r"""
    from hisatgenotype_modules._settings import (
        SANITY_CHECK,
        SETTINGS,
    )

    from hisatgenotype_modules._version import (
        HISAT2_RUNTIME_VERSION,
        LEGACY_RUNTIME_VERSION,
    )

    assert isinstance(SETTINGS, dict)
    assert SANITY_CHECK == SETTINGS["sanity_check"]
    assert LEGACY_RUNTIME_VERSION
    assert HISAT2_RUNTIME_VERSION
    """
)


class LazyPackagedResourceTests(unittest.TestCase):
    """Preserve public constants while delaying resource reads."""

    def run_child(
        self,
        script: str,
    ) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)

        environment.update(
            {
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONWARNINGS": "error",
            }
        )

        return subprocess.run(
            [
                sys.executable,
                "-c",
                script,
            ],
            cwd="/tmp",
            env=environment,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

    def test_resources_are_loaded_only_on_first_access(
        self,
    ) -> None:
        result = self.run_child(
            LAZY_LOADING_SCRIPT
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=(
                f"stdout:\n{result.stdout}\n"
                f"stderr:\n{result.stderr}"
            ),
        )

        payload = json.loads(result.stdout)

        self.assertEqual(
            payload["calls_after_import"],
            [],
        )

        self.assertEqual(
            payload["calls_after_settings"],
            [
                [
                    "hisatgenotype_modules",
                    "data/settings.json",
                ]
            ],
        )

        self.assertEqual(
            payload["calls_after_sanity_check"],
            payload["calls_after_settings"],
        )

        self.assertEqual(
            len(
                payload[
                    "calls_after_legacy_version"
                ]
            ),
            2,
        )

        self.assertEqual(
            len(
                payload[
                    "calls_after_hisat2_version"
                ]
            ),
            3,
        )

        self.assertTrue(
            payload["same_settings"]
        )

        self.assertTrue(
            payload["same_legacy_version"]
        )

        self.assertEqual(
            payload["sanity_check"],
            payload["settings_sanity_check"],
        )

        self.assertTrue(
            payload["legacy_version"]
        )

        self.assertTrue(
            payload["hisat2_version"]
        )

    def test_historical_from_imports_still_work(
        self,
    ) -> None:
        result = self.run_child(
            FROM_IMPORT_SCRIPT
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=(
                f"stdout:\n{result.stdout}\n"
                f"stderr:\n{result.stderr}"
            ),
        )

        self.assertEqual(
            result.stdout,
            "",
        )

        self.assertEqual(
            result.stderr,
            "",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
