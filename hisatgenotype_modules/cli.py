"""Installed console entry point for HISAT-genotype."""

from __future__ import annotations

import runpy
from typing import NoReturn


def main() -> NoReturn:
    """Execute the packaged historical HISAT-genotype CLI."""

    runpy.run_module(
        "hisatgenotype_modules._legacy_cli",
        run_name="__main__",
        alter_sys=True,
    )

    raise SystemExit(0)
