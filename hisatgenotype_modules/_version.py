"""Runtime version metadata distributed with HISAT-genotype."""

from __future__ import annotations

from pathlib import Path


_DATA_DIRECTORY = (
    Path(__file__).resolve().parent
    / "data"
)


def _load_packaged_version(
    filename: str,
    component: str,
) -> str:
    """Load packaged version text while preserving its contents."""

    path = _DATA_DIRECTORY / filename

    try:
        value = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"The packaged {component} version file is missing: "
            f"{path}"
        ) from exc
    except OSError as exc:
        raise RuntimeError(
            f"The packaged {component} version file cannot be read: "
            f"{path}"
        ) from exc

    if not value.strip():
        raise RuntimeError(
            f"The packaged {component} version file is empty: "
            f"{path}"
        )

    return value


LEGACY_RUNTIME_VERSION = _load_packaged_version(
    filename="VERSION",
    component="HISAT-genotype",
)

HISAT2_RUNTIME_VERSION = _load_packaged_version(
    filename="HISAT2_VERSION",
    component="HISAT2",
)
