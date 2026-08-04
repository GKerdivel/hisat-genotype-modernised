"""Tests for the common external-command runner contract."""

from __future__ import annotations

import gzip
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hisatgenotype_modules import _command_runner


class CommandRunnerTests(unittest.TestCase):
    """Validate argument handling and subprocess delegation."""

    def test_normalize_argv_accepts_strings_and_paths(
        self,
    ) -> None:
        result = _command_runner.normalize_argv(
            [
                Path("/usr/bin/tool"),
                "--output",
                Path("result file.txt"),
            ]
        )

        self.assertEqual(
            result,
            [
                "/usr/bin/tool",
                "--output",
                "result file.txt",
            ],
        )

    def test_command_string_is_rejected(self) -> None:
        with self.assertRaises(
            _command_runner.CommandArgumentError
        ):
            _command_runner.normalize_argv(
                "tool --option value"
            )

    def test_empty_argv_is_rejected(self) -> None:
        with self.assertRaises(
            _command_runner.CommandArgumentError
        ):
            _command_runner.normalize_argv([])

    def test_empty_executable_is_rejected(self) -> None:
        with self.assertRaises(
            _command_runner.CommandArgumentError
        ):
            _command_runner.normalize_argv(
                ["", "--option"]
            )

    def test_bytes_argument_is_rejected(self) -> None:
        with self.assertRaises(
            _command_runner.CommandArgumentError
        ):
            _command_runner.normalize_argv(
                ["tool", b"value"]
            )

    def test_null_byte_is_rejected(self) -> None:
        with self.assertRaises(
            _command_runner.CommandArgumentError
        ):
            _command_runner.normalize_argv(
                ["tool", "bad\x00value"]
            )

    def test_format_command_is_display_only(self) -> None:
        result = _command_runner.format_command(
            [
                "tool",
                "--output",
                "result file.txt",
            ]
        )

        self.assertEqual(
            result,
            "tool --output 'result file.txt'",
        )

    def test_spawn_command_forces_shell_false(
        self,
    ) -> None:
        stdin = object()
        stdout = object()
        stderr = object()
        environment = {"TEST": "1"}
        process = object()

        with mock.patch.object(
            _command_runner.subprocess,
            "Popen",
            return_value=process,
        ) as popen:
            result = _command_runner.spawn_command(
                ["tool", "--value", Path("file.txt")],
                stdin=stdin,
                stdout=stdout,
                stderr=stderr,
                cwd=Path("/tmp"),
                env=environment,
            )

        self.assertIs(result, process)

        popen.assert_called_once_with(
            ["tool", "--value", "file.txt"],
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
            cwd=Path("/tmp"),
            env=environment,
            shell=False,
        )

    def test_run_command_checks_by_default(
        self,
    ) -> None:
        completed = subprocess.CompletedProcess(
            args=["tool"],
            returncode=0,
        )

        with mock.patch.object(
            _command_runner.subprocess,
            "run",
            return_value=completed,
        ) as run:
            result = _command_runner.run_command(
                ["tool", "--value"],
                timeout=30,
            )

        self.assertIs(result, completed)

        run.assert_called_once_with(
            ["tool", "--value"],
            stdin=None,
            stdout=None,
            stderr=None,
            cwd=None,
            env=None,
            timeout=30,
            check=True,
            shell=False,
        )

    def test_run_command_can_preserve_unchecked_behavior(
        self,
    ) -> None:
        completed = subprocess.CompletedProcess(
            args=["tool"],
            returncode=7,
        )

        with mock.patch.object(
            _command_runner.subprocess,
            "run",
            return_value=completed,
        ) as run:
            result = _command_runner.run_command(
                ["tool"],
                check=False,
            )

        self.assertEqual(result.returncode, 7)

        self.assertFalse(
            run.call_args.kwargs["check"]
        )

        self.assertFalse(
            run.call_args.kwargs["shell"]
        )


    def test_spawn_command_passes_text_mode(
        self,
    ) -> None:
        process = object()

        with mock.patch.object(
            _command_runner.subprocess,
            "Popen",
            return_value=process,
        ) as popen:
            result = _command_runner.spawn_command(
                ["gzip"],
                stdin=subprocess.PIPE,
                text=True,
            )

        self.assertIs(result, process)

        popen.assert_called_once_with(
            ["gzip"],
            stdin=subprocess.PIPE,
            stdout=None,
            stderr=None,
            cwd=None,
            env=None,
            shell=False,
            text=True,
        )

    @unittest.skipUnless(
        shutil.which("gzip"),
        "gzip executable is not available",
    )
    def test_text_stream_materializes_gzip_fixture(
        self,
    ) -> None:
        payload = (
            "@fixture\n"
            "ACGTACGT\n"
            "+\n"
            "!!!!!!!!\n"
        )

        with tempfile.TemporaryDirectory(
            prefix="hisat-gzip-runner-"
        ) as temporary_directory:
            output_path = (
                Path(temporary_directory)
                / "fixture.fq.gz"
            )

            with output_path.open(
                "w",
                encoding="utf-8",
            ) as output_handle:
                process = (
                    _command_runner.spawn_command(
                        ["gzip"],
                        stdin=subprocess.PIPE,
                        stdout=output_handle,
                        stderr=subprocess.DEVNULL,
                        text=True,
                    )
                )

                self.assertIsNotNone(
                    process.stdin
                )

                process.stdin.write(payload)
                process.stdin.close()

                returncode = process.wait()

            self.assertEqual(returncode, 0)

            restored = gzip.decompress(
                output_path.read_bytes()
            ).decode("utf-8")

            self.assertEqual(
                restored,
                payload,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
