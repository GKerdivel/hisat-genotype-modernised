"""Tests for the external-command inventory tool."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ExternalCommandAuditTests(unittest.TestCase):
    """Validate detection without depending on repository counts."""

    def test_external_command_inventory(self) -> None:
        source_root = Path(__file__).resolve().parents[2]

        audit_script = (
            source_root
            / "tools"
            / "audit_external_commands.py"
        )

        with tempfile.TemporaryDirectory(
            prefix="hisat-command-audit-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            package = root / "package"
            output = root / "audit"

            package.mkdir()

            (package / "sample.py").write_text(
                "\n".join(
                    [
                        "import os",
                        "import subprocess",
                        "",
                        'os.system("echo unsafe")',
                        "",
                        "subprocess.run(",
                        '    ["echo", "safe"],',
                        "    check=True,",
                        ")",
                        "",
                        "subprocess.Popen(",
                        '    "echo piped | sort",',
                        "    shell=True,",
                        ")",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            (package / "commands.sh").write_text(
                "\n".join(
                    [
                        "#!/bin/sh",
                        "echo hello | sort",
                        "rm -f output.txt",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            environment["PYTHONDONTWRITEBYTECODE"] = "1"

            result = subprocess.run(
                [
                    sys.executable,
                    str(audit_script),
                    "--source-root",
                    str(package),
                    "--output",
                    str(output),
                ],
                cwd=root,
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

            summary = json.loads(
                (output / "summary.json").read_text(
                    encoding="utf-8",
                )
            )

            self.assertEqual(
                summary["python_call_count"],
                3,
            )

            self.assertEqual(
                summary["syntax_error_count"],
                0,
            )

            self.assertGreaterEqual(
                summary["shell_command_count"],
                2,
            )

            with (
                output / "python-calls.tsv"
            ).open(
                encoding="utf-8",
                newline="",
            ) as handle:
                rows = list(
                    csv.DictReader(
                        handle,
                        delimiter="\t",
                    )
                )

            apis = {
                row["api"]
                for row in rows
            }

            self.assertEqual(
                apis,
                {
                    "os.system",
                    "subprocess.run",
                    "subprocess.Popen",
                },
            )

            shell_calls = [
                row
                for row in rows
                if row["shell"] == "yes"
            ]

            self.assertEqual(
                len(shell_calls),
                2,
            )

            checked_run = next(
                row
                for row in rows
                if row["api"] == "subprocess.run"
            )

            self.assertEqual(
                checked_run["check"],
                "yes",
            )

            self.assertEqual(
                checked_run["risk"],
                "low",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
