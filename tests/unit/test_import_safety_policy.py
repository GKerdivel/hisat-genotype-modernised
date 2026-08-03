"""Regression test for reviewed module-level initialization."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ImportSafetyPolicyTests(unittest.TestCase):
    """Ensure that every static finding remains explicitly reviewed."""

    def test_all_import_findings_are_reviewed(self) -> None:
        source_root = Path(__file__).resolve().parents[2]

        audit_script = (
            source_root
            / "tools"
            / "audit_import_safety.py"
        )

        classifier_script = (
            source_root
            / "tools"
            / "classify_import_safety_findings.py"
        )

        with tempfile.TemporaryDirectory(
            prefix="hisat-import-policy-"
        ) as temporary_directory:
            root = Path(temporary_directory)
            audit_output = root / "audit"
            review_file = root / "review.tsv"
            summary_file = root / "summary.json"

            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            environment["PYTHONDONTWRITEBYTECODE"] = "1"

            audit_result = subprocess.run(
                [
                    sys.executable,
                    str(audit_script),
                    "--output",
                    str(audit_output),
                ],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )

            self.assertEqual(
                audit_result.returncode,
                0,
                msg=(
                    f"Audit failed\n"
                    f"stdout:\n{audit_result.stdout}\n"
                    f"stderr:\n{audit_result.stderr}"
                ),
            )

            classification_result = subprocess.run(
                [
                    sys.executable,
                    str(classifier_script),
                    "--findings",
                    str(audit_output / "findings.tsv"),
                    "--review",
                    str(review_file),
                    "--summary",
                    str(summary_file),
                ],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )

            self.assertEqual(
                classification_result.returncode,
                0,
                msg=(
                    f"Classification failed\n"
                    f"stdout:\n"
                    f"{classification_result.stdout}\n"
                    f"stderr:\n"
                    f"{classification_result.stderr}"
                ),
            )

            with review_file.open(
                encoding="utf-8",
                newline="",
            ) as handle:
                rows = list(
                    csv.DictReader(
                        handle,
                        delimiter="\t",
                    )
                )

            self.assertEqual(
                len(rows),
                0,
                msg=(
                    "The characterized import finding count "
                    "has changed."
                ),
            )

            self.assertTrue(
                all(
                    row["review_status"] == "classified"
                    for row in rows
                )
            )

            self.assertFalse(
                any(
                    row["planned_action"] == "remove_now"
                    for row in rows
                ),
                msg="An immediate cleanup action remains.",
            )

            forbidden_categories = {
                "top_level_call",
                "top_level_state_change",
            }

            self.assertFalse(
                any(
                    row["category"] in forbidden_categories
                    for row in rows
                ),
                msg=(
                    "An executable call or state declaration "
                    "was reintroduced at module scope."
                ),
            )

            summary = json.loads(
                summary_file.read_text(
                    encoding="utf-8",
                )
            )

            self.assertEqual(
                summary["status_counts"],
                {},
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
