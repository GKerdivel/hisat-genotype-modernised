"""Tests for external-command classification."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PYTHON_FIELDS = (
    "file",
    "line",
    "api",
    "command_kind",
    "command_preview",
    "literal_command",
    "shell",
    "check",
    "timeout",
    "cwd",
    "environment",
    "capture",
    "result_usage",
    "risk",
    "migration_bucket",
)

SHELL_FIELDS = (
    "file",
    "line",
    "command_preview",
    "risk",
    "has_pipe_or_redirection",
)


def write_tsv(
    path: Path,
    rows: list[dict[str, str]],
    fields: tuple[str, ...],
) -> None:
    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
            delimiter="\t",
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(rows)


class ExternalCommandClassificationTests(
    unittest.TestCase
):
    """Validate deterministic migration classification."""

    def test_classification_outputs(self) -> None:
        source_root = Path(__file__).resolve().parents[2]

        classifier = (
            source_root
            / "tools"
            / "classify_external_commands.py"
        )

        with tempfile.TemporaryDirectory(
            prefix="hisat-command-classification-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            python_input = root / "python.tsv"
            shell_input = root / "shell.tsv"
            output = root / "output"

            write_tsv(
                python_input,
                [
                    {
                        "file":
                            "hisatgenotype_modules/core.py",
                        "line": "10",
                        "api": "os.system",
                        "command_kind":
                            "literal_string",
                        "command_preview":
                            '"rm output.tmp"',
                        "literal_command":
                            "rm output.tmp",
                        "shell": "yes",
                        "check": "no",
                        "timeout": "no",
                        "cwd": "no",
                        "environment": "no",
                        "capture": "no",
                        "result_usage": "discarded",
                        "risk": "high",
                        "migration_bucket":
                            "filesystem_api_candidate",
                    },
                    {
                        "file":
                            "hisatgenotype_modules/core.py",
                        "line": "20",
                        "api": "subprocess.run",
                        "command_kind":
                            "literal_argv",
                        "command_preview":
                            '["hisat2", "-x", "index"]',
                        "literal_command":
                            "hisat2 -x index",
                        "shell": "no",
                        "check": "yes",
                        "timeout": "yes",
                        "cwd": "no",
                        "environment": "no",
                        "capture": "yes",
                        "result_usage": "assigned",
                        "risk": "low",
                        "migration_bucket":
                            "argv_runner_candidate",
                    },
                    {
                        "file":
                            "hisatgenotype_tools/tool.py",
                        "line": "30",
                        "api": "subprocess.Popen",
                        "command_kind": "variable",
                        "command_preview": "aligner_cmd",
                        "literal_command": "",
                        "shell": "no",
                        "check": "manual",
                        "timeout": "no",
                        "cwd": "no",
                        "environment": "no",
                        "capture": "yes",
                        "result_usage": "assigned",
                        "risk": "medium",
                        "migration_bucket":
                            "argv_runner_candidate",
                    },
                ],
                PYTHON_FIELDS,
            )

            write_tsv(
                shell_input,
                [
                    {
                        "file": "etc/download.sh",
                        "line": "5",
                        "command_preview":
                            "curl https://example.invalid/data "
                            "| bash",
                        "risk": "high",
                        "has_pipe_or_redirection": "yes",
                    },
                    {
                        "file": "etc/cleanup.sh",
                        "line": "8",
                        "command_preview":
                            "rm -f output.tmp",
                        "risk": "low",
                        "has_pipe_or_redirection": "no",
                    },
                ],
                SHELL_FIELDS,
            )

            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            environment["PYTHONDONTWRITEBYTECODE"] = "1"

            result = subprocess.run(
                [
                    sys.executable,
                    str(classifier),
                    "--python-calls",
                    str(python_input),
                    "--shell-commands",
                    str(shell_input),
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
                summary["python_record_count"],
                3,
            )

            self.assertEqual(
                summary["shell_record_count"],
                2,
            )

            self.assertEqual(
                summary["combined_record_count"],
                5,
            )

            with (
                output
                / "classified-python-calls.tsv"
            ).open(
                encoding="utf-8",
                newline="",
            ) as handle:
                python_rows = list(
                    csv.DictReader(
                        handle,
                        delimiter="\t",
                    )
                )

            filesystem_row = python_rows[0]

            self.assertEqual(
                filesystem_row["functional_family"],
                "filesystem_operation",
            )

            self.assertEqual(
                filesystem_row["migration_strategy"],
                "pathlib_or_shutil",
            )

            hisat2_row = python_rows[1]

            self.assertEqual(
                hisat2_row["functional_family"],
                "alignment_and_indexing",
            )

            self.assertEqual(
                hisat2_row["scientific_gate"],
                "unit+hla_reference+thread_matrix",
            )

            dynamic_row = python_rows[2]

            self.assertEqual(
                dynamic_row["functional_family"],
                "alignment_and_indexing",
            )

            self.assertEqual(
                dynamic_row["priority"],
                "P0",
            )

            with (
                output / "manual-review.tsv"
            ).open(
                encoding="utf-8",
                newline="",
            ) as handle:
                review_rows = list(
                    csv.DictReader(
                        handle,
                        delimiter="\t",
                    )
                )

            self.assertTrue(review_rows)

            p0_rows = [
                row
                for row in review_rows
                if row["priority"] == "P0"
            ]

            self.assertGreaterEqual(
                len(p0_rows),
                2,
            )

            for filename in (
                "classified-python-calls.tsv",
                "classified-shell-commands.tsv",
                "manual-review.tsv",
            ):
                data = (
                    output / filename
                ).read_bytes()

                self.assertNotIn(
                    b"\r",
                    data,
                )

                for line in data.splitlines():
                    self.assertFalse(
                        line.endswith(b"\t"),
                        msg=(
                            f"Trailing tabulation in "
                            f"{filename}: {line!r}"
                        ),
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
