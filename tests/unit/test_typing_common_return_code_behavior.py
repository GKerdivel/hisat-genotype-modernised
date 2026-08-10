"""Behavioral tests for typing-common blocking command hardening."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from hisatgenotype_modules import (
    hisatgenotype_typing_common as typing_common,
)


class TypingCommonReturnCodeBehaviorTests(
    unittest.TestCase
):
    def test_required_genome_download_failure_propagates(
        self,
    ):
        def failing_runner(
            argv,
            **kwargs,
        ):
            self.assertIs(
                kwargs["check"],
                True,
            )

            raise subprocess.CalledProcessError(
                8,
                argv,
            )

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                typing_common,
                "check_files",
                return_value=False,
            ), mock.patch.object(
                typing_common,
                "run_command",
                side_effect=failing_runner,
            ) as runner:

                with self.assertRaises(
                    subprocess.CalledProcessError
                ):
                    typing_common.download_genome_and_index(
                        tmp
                    )

        self.assertEqual(
            runner.call_count,
            1,
        )

        self.assertEqual(
            runner.call_args.args[0][0],
            "wget",
        )

    def test_genome_cleanup_failure_is_best_effort(
        self,
    ):
        calls = []

        def fake_runner(
            argv,
            **kwargs,
        ):
            argv = list(argv)

            calls.append(
                (
                    argv,
                    dict(kwargs),
                )
            )

            # wget
            if len(calls) == 1:
                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            # tar
            if len(calls) == 2:
                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            # rm : non-zero intentionally tolerated.
            if len(calls) == 3:
                self.assertEqual(
                    argv,
                    [
                        "rm",
                        "grch38.tar.gz",
                    ],
                )

                self.assertIs(
                    kwargs["check"],
                    False,
                )

                return subprocess.CompletedProcess(
                    argv,
                    1,
                )

            # We must reach the next required command.
            if len(calls) == 4:
                self.assertEqual(
                    argv,
                    [
                        "hisat2-inspect",
                        "grch38/genome",
                    ],
                )

                self.assertIs(
                    kwargs["check"],
                    True,
                )

                # Stop the scenario here.
                raise subprocess.CalledProcessError(
                    9,
                    argv,
                )

            self.fail(
                "Unexpected command: "
                + repr(argv)
            )

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()

            try:
                os.chdir(tmp)

                with mock.patch.object(
                    typing_common,
                    "check_files",
                    return_value=False,
                ), mock.patch.object(
                    typing_common,
                    "run_command",
                    side_effect=fake_runner,
                ):
                    with self.assertRaises(
                        subprocess.CalledProcessError
                    ):
                        typing_common.download_genome_and_index(
                            tmp
                        )

            finally:
                os.chdir(previous)

        self.assertEqual(
            len(calls),
            4,
        )

    def test_required_genotype_download_failure_propagates(
        self,
    ):
        def failing_runner(
            argv,
            **kwargs,
        ):
            self.assertIs(
                kwargs["check"],
                True,
            )

            raise subprocess.CalledProcessError(
                8,
                argv,
            )

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                typing_common,
                "run_command",
                side_effect=failing_runner,
            ) as runner:

                with self.assertRaises(
                    subprocess.CalledProcessError
                ):
                    typing_common.download_genotype_genome(
                        tmp
                    )

        self.assertEqual(
            runner.call_count,
            1,
        )

        self.assertEqual(
            runner.call_args.args[0][0],
            "wget",
        )

    def test_genotype_cleanup_failure_is_best_effort(
        self,
    ):
        calls = []

        def fake_runner(
            argv,
            **kwargs,
        ):
            argv = list(argv)

            calls.append(
                (
                    argv,
                    dict(kwargs),
                )
            )

            # wget
            if len(calls) == 1:
                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            # tar
            if len(calls) == 2:
                self.assertIs(
                    kwargs["check"],
                    True,
                )

                return subprocess.CompletedProcess(
                    argv,
                    0,
                )

            # rm : deliberately fails but must not abort.
            if len(calls) == 3:
                self.assertEqual(
                    argv,
                    [
                        "rm",
                        "genotype_genome_20180128.tar.gz",
                    ],
                )

                self.assertIs(
                    kwargs["check"],
                    False,
                )

                return subprocess.CompletedProcess(
                    argv,
                    1,
                )

            # The required mv must still be attempted.
            if len(calls) == 4:
                self.assertEqual(
                    argv[0],
                    "mv",
                )

                self.assertIs(
                    kwargs["check"],
                    True,
                )

                raise subprocess.CalledProcessError(
                    9,
                    argv,
                )

            self.fail(
                "Unexpected command: "
                + repr(argv)
            )

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                typing_common,
                "run_command",
                side_effect=fake_runner,
            ), mock.patch.object(
                typing_common.glob,
                "glob",
                return_value=[
                    "genotype_genome_reference"
                ],
            ):
                with self.assertRaises(
                    subprocess.CalledProcessError
                ):
                    typing_common.download_genotype_genome(
                        tmp
                    )

        self.assertEqual(
            len(calls),
            4,
        )

        self.assertEqual(
            calls[3][0],
            [
                "mv",
                "genotype_genome_reference",
                tmp,
            ],
        )

    def test_clone_failure_prevents_move(
        self,
    ):
        def failing_runner(
            argv,
            **kwargs,
        ):
            self.assertIs(
                kwargs["check"],
                True,
            )

            raise subprocess.CalledProcessError(
                128,
                argv,
            )

        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)

            with mock.patch.object(
                typing_common,
                "run_command",
                side_effect=failing_runner,
            ) as runner, mock.patch.object(
                typing_common,
                "_move_path_compat",
            ) as mover:

                with self.assertRaises(
                    subprocess.CalledProcessError
                ):
                    typing_common.clone_hisatgenotype_database(
                        str(destination)
                    )

        self.assertEqual(
            runner.call_count,
            1,
        )

        mover.assert_not_called()


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
