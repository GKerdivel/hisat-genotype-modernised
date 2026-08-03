"""Characterization tests for module import behavior."""

from __future__ import annotations

import importlib
import pkgutil
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


PACKAGE_NAMES = (
    "hisatgenotype_modules",
    "hisatgenotype_tools",
)


def discover_runtime_modules() -> tuple[str, ...]:
    """Discover every directly packaged runtime module."""

    module_names: set[str] = set()

    for package_name in PACKAGE_NAMES:
        package = importlib.import_module(
            package_name
        )

        module_names.add(package_name)

        for module_info in pkgutil.iter_modules(
            package.__path__,
            prefix=f"{package.__name__}.",
        ):
            module_names.add(module_info.name)

    return tuple(sorted(module_names))


RUNTIME_MODULES = discover_runtime_modules()



CHILD_SCRIPT = textwrap.dedent(
    r"""
    from __future__ import annotations

    import importlib
    import json
    import os
    import sys
    from pathlib import Path


    module_name = sys.argv[1]
    current_directory = Path(sys.argv[2])
    home_directory = Path(sys.argv[3])
    result_file = Path(sys.argv[4])


    def snapshot(root: Path) -> list[str]:
        entries = []

        if not root.exists():
            return entries

        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)

            suffix = "/" if path.is_dir() else ""

            entries.append(
                f"{relative}{suffix}"
            )

        return entries


    before_current = snapshot(current_directory)
    before_home = snapshot(home_directory)
    original_cwd = os.getcwd()

    importlib.import_module(module_name)

    final_cwd = os.getcwd()
    after_current = snapshot(current_directory)
    after_home = snapshot(home_directory)

    payload = {
        "module": module_name,
        "original_cwd": original_cwd,
        "final_cwd": final_cwd,
        "cwd_unchanged": original_cwd == final_cwd,
        "created_in_cwd": sorted(
            set(after_current) - set(before_current)
        ),
        "created_in_home": sorted(
            set(after_home) - set(before_home)
        ),
    }

    result_file.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    """
)


class ImportSafetyTests(unittest.TestCase):
    """Verify that importing runtime modules has no external side effects."""

    def test_runtime_modules_import_safely(self) -> None:
        for module_name in RUNTIME_MODULES:
            with self.subTest(module=module_name):
                with tempfile.TemporaryDirectory(
                    prefix="hisat-import-test-"
                ) as temporary_directory:
                    root = Path(temporary_directory)
                    current_directory = root / "cwd"
                    home_directory = root / "home"
                    result_file = root / "result.json"

                    current_directory.mkdir()
                    home_directory.mkdir()

                    environment = os.environ.copy()
                    environment.pop("PYTHONPATH", None)

                    environment.update(
                        {
                            "HOME": str(home_directory),
                            "LANG": "C.UTF-8",
                            "LC_ALL": "C.UTF-8",
                            "PYTHONDONTWRITEBYTECODE": "1",
                            "PYTHONWARNINGS": "ignore",
                        }
                    )

                    result = subprocess.run(
                        [
                            sys.executable,
                            "-c",
                            CHILD_SCRIPT,
                            module_name,
                            str(current_directory),
                            str(home_directory),
                            str(result_file),
                        ],
                        cwd=current_directory,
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
                            f"Import failed for {module_name}\n"
                            f"stdout:\n{result.stdout}\n"
                            f"stderr:\n{result.stderr}"
                        ),
                    )

                    self.assertEqual(
                        result.stdout,
                        "",
                        msg=(
                            f"{module_name} wrote to stdout:\n"
                            f"{result.stdout}"
                        ),
                    )

                    self.assertEqual(
                        result.stderr,
                        "",
                        msg=(
                            f"{module_name} wrote to stderr:\n"
                            f"{result.stderr}"
                        ),
                    )

                    self.assertTrue(
                        result_file.is_file(),
                        msg=(
                            f"No import report produced for "
                            f"{module_name}"
                        ),
                    )

                    payload = json.loads(
                        result_file.read_text(
                            encoding="utf-8"
                        )
                    )

                    self.assertTrue(
                        payload["cwd_unchanged"],
                        msg=(
                            f"{module_name} changed cwd from "
                            f"{payload['original_cwd']} to "
                            f"{payload['final_cwd']}"
                        ),
                    )

                    self.assertEqual(
                        payload["created_in_cwd"],
                        [],
                        msg=(
                            f"{module_name} created entries in cwd: "
                            f"{payload['created_in_cwd']}"
                        ),
                    )

                    self.assertEqual(
                        payload["created_in_home"],
                        [],
                        msg=(
                            f"{module_name} created entries in HOME: "
                            f"{payload['created_in_home']}"
                        ),
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
