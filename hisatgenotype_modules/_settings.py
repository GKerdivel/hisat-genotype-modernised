"""Access to settings distributed with HISAT-genotype."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


_SETTINGS_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "settings.json"
)


def load_settings() -> Dict[str, Any]:
    """Load the packaged HISAT-genotype settings."""

    try:
        with _SETTINGS_FILE.open(
            mode="r",
            encoding="utf-8",
        ) as handle:
            settings = json.load(handle)
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Packaged HISAT-genotype settings are missing: "
            f"{_SETTINGS_FILE}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Packaged HISAT-genotype settings are invalid: "
            f"{_SETTINGS_FILE}"
        ) from exc

    if "sanity_check" not in settings:
        raise RuntimeError(
            "Missing required 'sanity_check' setting in "
            f"{_SETTINGS_FILE}"
        )

    return settings


SETTINGS = load_settings()

# Preserve the exact legacy value and type during packaging
# modernization. Conversion to a real Boolean would be a
# behavioral change and must be handled separately.
SANITY_CHECK = SETTINGS["sanity_check"]
