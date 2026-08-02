"""Runtime version information for HISAT-genotype."""

from __future__ import annotations

from pathlib import Path


_VERSION_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "VERSION"
)


def load_legacy_runtime_version() -> str:
    """Load the historical runtime version shipped with the package."""

    try:
        value = _VERSION_FILE.read_text(
            encoding="utf-8",
        ).strip()
    except FileNotFoundError as exc:
        raise RuntimeError(
            "The packaged HISAT-genotype VERSION file "
            f"is missing: {_VERSION_FILE}"
        ) from exc
    except OSError as exc:
        raise RuntimeError(
            "The packaged HISAT-genotype VERSION file "
            f"cannot be read: {_VERSION_FILE}"
        ) from exc

    if not value:
        raise RuntimeError(
            "The packaged HISAT-genotype VERSION file "
            f"is empty: {_VERSION_FILE}"
        )

    return value


LEGACY_RUNTIME_VERSION = load_legacy_runtime_version()
