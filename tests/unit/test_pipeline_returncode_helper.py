"""Tests for pipeline return-code policy."""

from __future__ import annotations

import subprocess
import unittest

from hisatgenotype_modules._command_runner import (
    check_pipeline_returncodes,
)


class FakeProcess:
    def __init__(
        self,
        returncode,
        args,
    ):
        self.returncode = returncode
        self.args = args


class PipelineReturnCodeHelperTests(
    unittest.TestCase
):
    def test_both_success_is_accepted(
        self,
    ):
        producer = FakeProcess(
            0,
            ["producer"],
        )

        consumer = FakeProcess(
            0,
            ["consumer"],
        )

        self.assertIsNone(
            check_pipeline_returncodes(
                producer,
                consumer,
            )
        )


    def test_producer_failure_propagates(
        self,
    ):
        producer = FakeProcess(
            17,
            ["producer"],
        )

        consumer = FakeProcess(
            0,
            ["consumer"],
        )

        with self.assertRaises(
            subprocess.CalledProcessError
        ) as raised:
            check_pipeline_returncodes(
                producer,
                consumer,
            )

        self.assertEqual(
            raised.exception.returncode,
            17,
        )

        self.assertEqual(
            raised.exception.cmd,
            ["producer"],
        )


    def test_consumer_failure_propagates(
        self,
    ):
        producer = FakeProcess(
            0,
            ["producer"],
        )

        consumer = FakeProcess(
            23,
            ["consumer"],
        )

        with self.assertRaises(
            subprocess.CalledProcessError
        ) as raised:
            check_pipeline_returncodes(
                producer,
                consumer,
            )

        self.assertEqual(
            raised.exception.returncode,
            23,
        )

        self.assertEqual(
            raised.exception.cmd,
            ["consumer"],
        )


    def test_consumer_has_precedence_if_both_fail(
        self,
    ):
        producer = FakeProcess(
            141,
            ["producer"],
        )

        consumer = FakeProcess(
            9,
            ["consumer"],
        )

        with self.assertRaises(
            subprocess.CalledProcessError
        ) as raised:
            check_pipeline_returncodes(
                producer,
                consumer,
            )

        self.assertEqual(
            raised.exception.returncode,
            9,
        )

        self.assertEqual(
            raised.exception.cmd,
            ["consumer"],
        )


    def test_unfinished_pipeline_is_rejected(
        self,
    ):
        producer = FakeProcess(
            None,
            ["producer"],
        )

        consumer = FakeProcess(
            0,
            ["consumer"],
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "before both child processes",
        ):
            check_pipeline_returncodes(
                producer,
                consumer,
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
