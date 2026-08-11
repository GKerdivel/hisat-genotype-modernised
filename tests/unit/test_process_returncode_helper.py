"""Tests for the asynchronous process return-code helper."""

from __future__ import annotations

import subprocess
import unittest

from hisatgenotype_modules._command_runner import (
    check_process_returncode,
)


class FakeProcess:
    def __init__(
        self,
        returncode,
        args,
    ):
        self.returncode = returncode
        self.args = args


class ProcessReturnCodeHelperTests(
    unittest.TestCase
):
    def test_zero_return_code_is_accepted(
        self,
    ):
        process = FakeProcess(
            0,
            ["tool", "--ok"],
        )

        result = (
            check_process_returncode(
                process
            )
        )

        self.assertIsNone(
            result
        )

    def test_nonzero_return_code_raises(
        self,
    ):
        process = FakeProcess(
            17,
            ["tool", "--fail"],
        )

        with self.assertRaises(
            subprocess.CalledProcessError
        ) as raised:
            check_process_returncode(
                process
            )

        self.assertEqual(
            raised.exception.returncode,
            17,
        )

        self.assertEqual(
            raised.exception.cmd,
            ["tool", "--fail"],
        )

    def test_unfinished_process_is_rejected(
        self,
    ):
        process = FakeProcess(
            None,
            ["tool"],
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "before it has completed",
        ):
            check_process_returncode(
                process
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
