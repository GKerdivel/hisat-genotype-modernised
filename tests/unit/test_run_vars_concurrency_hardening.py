"""Concurrency hardening contract for run_vars."""

from __future__ import annotations

import unittest
from unittest import mock

from hisatgenotype_modules import _legacy_cli


class FakeAsyncResult:

    def __init__(
        self,
        events,
        base,
        error=None,
    ):
        self.events = events
        self.base = base
        self.error = error


    def get(self):
        self.events.append(
            (
                "get",
                self.base,
            )
        )

        if self.error is not None:
            raise self.error


class FakePool:

    def __init__(
        self,
        failures=None,
    ):
        self.events = []
        self.failures = (
            failures
            if failures is not None
            else {}
        )


    def apply_async(
        self,
        function,
        args=(),
        **kwargs,
    ):
        base = args[0]

        self.events.append(
            (
                "apply",
                base,
            )
        )

        return FakeAsyncResult(
            self.events,
            base,
            self.failures.get(base),
        )


    def close(self):
        self.events.append(
            (
                "close",
                None,
            )
        )


    def join(self):
        self.events.append(
            (
                "join",
                None,
            )
        )


class RunVarsConcurrencyHardeningTests(
    unittest.TestCase
):

    def run_with_pool(
        self,
        pool,
        bases,
        database_entries=None,
    ):
        if database_entries is None:
            database_entries = []

        with (
            mock.patch.object(
                _legacy_cli.typing_common,
                "clone_hisatgenotype_database",
            ),
            mock.patch.object(
                _legacy_cli,
                "_create_process_pool",
                return_value=pool,
            ),
            mock.patch.object(
                _legacy_cli.os,
                "listdir",
                return_value=database_entries,
            ),
        ):
            _legacy_cli.run_vars(
                bases,
                "/tmp/hisat-test",
                2,
                [],
                0,
                0,
                False,
                0.0,
                0,
                False,
                False,
                False,
            )


    def test_every_async_result_is_checked(
        self,
    ):
        pool = FakePool()

        self.run_with_pool(
            pool,
            [
                "alpha",
                "beta",
                "gamma",
            ],
        )

        self.assertEqual(
            pool.events,
            [
                ("apply", "alpha"),
                ("apply", "beta"),
                ("apply", "gamma"),
                ("get", "alpha"),
                ("get", "beta"),
                ("get", "gamma"),
                ("close", None),
                ("join", None),
            ],
        )


    def test_earlier_worker_failure_is_propagated(
        self,
    ):
        failure = RuntimeError(
            "failure from alpha"
        )

        pool = FakePool(
            {
                "alpha": failure,
            }
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "failure from alpha",
        ):
            self.run_with_pool(
                pool,
                [
                    "alpha",
                    "beta",
                ],
            )

        # Les deux travaux sont soumis avant
        # l'attente, mais l'échec du premier
        # n'est plus masqué par le second.
        self.assertEqual(
            pool.events,
            [
                ("apply", "alpha"),
                ("apply", "beta"),
                ("get", "alpha"),
                ("close", None),
                ("join", None),
            ],
        )


    def test_pool_is_joined_when_get_fails(
        self,
    ):
        pool = FakePool(
            {
                "beta":
                    ValueError(
                        "worker failure"
                    ),
            }
        )

        with self.assertRaises(
            ValueError
        ):
            self.run_with_pool(
                pool,
                [
                    "alpha",
                    "beta",
                ],
            )

        self.assertEqual(
            pool.events[-2:],
            [
                ("close", None),
                ("join", None),
            ],
        )


    def test_no_worker_does_not_reference_undefined_err(
        self,
    ):
        pool = FakePool()

        self.run_with_pool(
            pool,
            None,
            database_entries=[
                ".git",
                "README.md",
            ],
        )

        self.assertEqual(
            pool.events,
            [
                ("close", None),
                ("join", None),
            ],
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
