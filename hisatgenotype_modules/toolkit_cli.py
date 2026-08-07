"""Installed console entry point for the HISAT-genotype toolkit."""

from __future__ import annotations

import argparse
import pkgutil
import subprocess
from ._command_runner import run_command
import sys
from typing import Dict, List, Optional, Sequence

import hisatgenotype_tools


def _command_name(module_name: str) -> str:
    """Convert an installed module name into a toolkit command."""

    name = module_name

    for prefix in (
        "hisatgenotype_",
        "run_",
    ):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break

    return name.replace("_", "-")


def _discover_tools() -> Dict[str, str]:
    """Return toolkit command names mapped to installed modules."""

    tools: Dict[str, str] = {}

    for module_info in pkgutil.iter_modules(
        hisatgenotype_tools.__path__
    ):
        module_name = module_info.name

        if not module_name.startswith(
            ("hisatgenotype_", "run_")
        ):
            continue

        command_name = _command_name(module_name)

        if command_name in tools:
            raise RuntimeError(
                "Duplicate HISAT-genotype toolkit command "
                f"{command_name!r}: "
                f"{tools[command_name]!r} and "
                f"{module_name!r}"
            )

        tools[command_name] = module_name

    if not tools:
        raise RuntimeError(
            "No HISAT-genotype toolkit modules were found "
            "in the installed package."
        )

    return dict(sorted(tools.items()))


def _build_parser(
    tools: Dict[str, str],
) -> argparse.ArgumentParser:
    """Create the toolkit command-line parser."""

    parser = argparse.ArgumentParser(
        description="HISAT-genotype Toolkit"
    )

    parser.add_argument(
        "--see-script",
        dest="see_script",
        action="store_true",
        help=(
            "Print the exact Python module and options "
            "being run"
        ),
    )

    subparsers = parser.add_subparsers(
        title="Tools",
        dest="tool",
        help=(
            "HISAT-genotype tools and individual scripts"
        ),
    )

    for command_name, module_name in tools.items():
        tool_parser = subparsers.add_parser(
            command_name,
            help=f"{module_name}.py",
            add_help=False,
        )

        tool_parser.add_argument(
            "-h",
            "--help",
            dest="tool_help",
            action="store_true",
            help="Show help for the selected tool",
        )

    return parser


def _build_command(
    module_name: str,
    additional: Sequence[str],
    tool_help: bool,
) -> List[str]:
    """Build the command used to execute an installed tool."""

    command = [
        sys.executable,
        "-m",
        f"hisatgenotype_tools.{module_name}",
    ]

    command.extend(additional)

    if tool_help:
        command.append("--help")

    return command


def main(
    argv: Optional[Sequence[str]] = None,
) -> int:
    """Run the installed HISAT-genotype toolkit."""

    tools = _discover_tools()
    parser = _build_parser(tools)

    args, additional = parser.parse_known_args(argv)

    if args.tool is None:
        parser.error(
            "a toolkit command must be selected"
        )

    if (
        not additional
        and not args.tool_help
        and args.tool != "conc-results"
    ):
        parser.error(
            "please provide options for the selected tool"
        )

    module_name = tools[args.tool]

    command = _build_command(
        module_name=module_name,
        additional=additional,
        tool_help=args.tool_help,
    )

    if args.see_script:
        print(command)

    code = run_command(
        command,
        check=False,
    ).returncode

    if code != 0:
        print(
            f"Tool exited with error {code}",
            file=sys.stderr,
        )

    return code
