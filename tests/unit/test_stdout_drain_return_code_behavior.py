"""Behavioral tests for phase 6.9C2 stdout-drain hardening."""

from __future__ import annotations

import subprocess
import unittest
from unittest import mock

from hisatgenotype_tools import (
    hisatgenotype_extract_codis_data
    as extract_codis,
)


class DrainAwareStdout:
    def __init__(
        self,
        lines,
    ):
        self.lines = list(lines)
        self.exhausted = False

    def __iter__(self):
        for line in self.lines:
            yield line

        self.exhausted = True


class FakeProcess:
    def __init__(
        self,
        lines,
        returncode,
        args,
    ):
        self.stdout = DrainAwareStdout(
            lines
        )
        self._final_returncode = (
            returncode
        )
        self.returncode = None
        self.args = args
        self.wait_called = False

    def wait(self):
        if not self.stdout.exhausted:
            raise AssertionError(
                "wait() called before stdout "
                "was completely drained"
            )

        self.wait_called = True
        self.returncode = (
            self._final_returncode
        )

        return self.returncode


class StdoutDrainReturnCodeBehaviorTests(
    unittest.TestCase
):
    def test_success_waits_after_drain_and_returns_output(
        self,
    ):
        process = FakeProcess(
            [
                "first\n",
                "second\n",
            ],
            0,
            [
                "wget",
                "-O",
                "-",
                "https://example.test",
            ],
        )

        with mock.patch.object(
            extract_codis,
            "spawn_command",
            return_value=process,
        ) as spawn:
            result = (
                extract_codis.get_html(
                    "https://example.test"
                )
            )

        self.assertEqual(
            result,
            "first\nsecond\n",
        )

        self.assertTrue(
            process.stdout.exhausted
        )

        self.assertTrue(
            process.wait_called
        )

        spawn.assert_called_once()


    def test_nonzero_status_propagates_after_stdout_drain(
        self,
    ):
        process = FakeProcess(
            [
                "partial output\n",
            ],
            23,
            [
                "wget",
                "-O",
                "-",
                "https://example.test",
            ],
        )

        with mock.patch.object(
            extract_codis,
            "spawn_command",
            return_value=process,
        ):
            with self.assertRaises(
                subprocess.CalledProcessError
            ) as raised:
                extract_codis.get_html(
                    "https://example.test"
                )

        self.assertTrue(
            process.stdout.exhausted
        )

        self.assertTrue(
            process.wait_called
        )

        self.assertEqual(
            raised.exception.returncode,
            23,
        )

        self.assertEqual(
            raised.exception.cmd,
            process.args,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
