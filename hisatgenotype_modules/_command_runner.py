"""Safe primitives for launching external commands.

This module does not decide which commands should be executed. It provides
a small, testable contract that forbids implicit shell execution and
normalizes argv values before passing them to subprocess.
"""

from __future__ import annotations

import os
import shlex
import subprocess
from typing import Iterable, Mapping, Optional, Sequence, Union


PathArgument = Union[str, os.PathLike]
CommandArguments = Sequence[PathArgument]


class CommandArgumentError(ValueError):
    """Raised when an external command argument list is invalid."""


def normalize_argv(
    argv: CommandArguments,
) -> list[str]:
    """Return a validated list of string command arguments.

    String and bytes objects are rejected as complete commands because
    accepting them could accidentally reintroduce shell-style command
    construction.
    """

    if isinstance(argv, (str, bytes)):
        raise CommandArgumentError(
            "Command arguments must be a sequence, not a command string."
        )

    try:
        values = list(argv)
    except TypeError as error:
        raise CommandArgumentError(
            "Command arguments must be iterable."
        ) from error

    if not values:
        raise CommandArgumentError(
            "Command arguments cannot be empty."
        )

    normalized = []

    for index, value in enumerate(values):
        if isinstance(value, bytes):
            raise CommandArgumentError(
                "Command arguments cannot contain bytes "
                f"(index {index})."
            )

        try:
            normalized_value = os.fspath(value)
        except TypeError as error:
            raise CommandArgumentError(
                "Command arguments must contain only strings "
                f"or path-like objects (index {index})."
            ) from error

        if not isinstance(normalized_value, str):
            raise CommandArgumentError(
                "Path-like command arguments must resolve to strings "
                f"(index {index})."
            )

        if "\x00" in normalized_value:
            raise CommandArgumentError(
                f"Command argument contains a null byte (index {index})."
            )

        normalized.append(normalized_value)

    if not normalized[0]:
        raise CommandArgumentError(
            "Command executable cannot be empty."
        )

    return normalized


def format_command(
    argv: CommandArguments,
) -> str:
    """Return a display-only shell-escaped representation of argv."""

    return shlex.join(normalize_argv(argv))


def check_process_returncode(process) -> None:
    """Raise if an already-completed child process failed."""

    returncode = process.returncode

    if returncode is None:
        raise RuntimeError(
            "Cannot inspect a child process "
            "before it has completed."
        )

    if returncode != 0:
        raise subprocess.CalledProcessError(
            returncode,
            process.args,
        )


def check_pipeline_returncodes(
    producer,
    consumer,
) -> None:
    """Raise after both pipeline processes have completed.

    Consumer failure has precedence because a failing consumer
    may legitimately cause the producer to terminate via SIGPIPE.
    """

    if (
        producer.returncode is None
        or consumer.returncode is None
    ):
        raise RuntimeError(
            "Cannot inspect a pipeline before "
            "both child processes have completed."
        )

    if consumer.returncode != 0:
        raise subprocess.CalledProcessError(
            consumer.returncode,
            consumer.args,
        )

    if producer.returncode != 0:
        raise subprocess.CalledProcessError(
            producer.returncode,
            producer.args,
        )


def spawn_command(
    argv: CommandArguments,
    *,
    stdin=None,
    stdout=None,
    stderr=None,
    cwd: Optional[PathArgument] = None,
    env: Optional[Mapping[str, str]] = None,
    text: Optional[bool] = None,
) -> subprocess.Popen:
    """Start a command without invoking a shell.

    The returned process remains the caller's responsibility. This
    function is intended for explicit pipelines and streaming
    operations.
    """

    normalized = normalize_argv(argv)

    popen_kwargs = {
        "stdin": stdin,
        "stdout": stdout,
        "stderr": stderr,
        "cwd": cwd,
        "env": env,
        "shell": False,
    }

    if text is not None:
        popen_kwargs["text"] = text

    return subprocess.Popen(
        normalized,
        **popen_kwargs,
    )

def run_command(
    argv: CommandArguments,
    *,
    stdin=None,
    stdout=None,
    stderr=None,
    cwd: Optional[PathArgument] = None,
    env: Optional[Mapping[str, str]] = None,
    timeout: Optional[float] = None,
    check: bool = True,
) -> subprocess.CompletedProcess:
    """Run a command to completion without invoking a shell."""

    normalized = normalize_argv(argv)

    return subprocess.run(
        normalized,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        cwd=cwd,
        env=env,
        timeout=timeout,
        check=check,
        shell=False,
    )
