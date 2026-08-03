"""Lazy access to packaged HISAT-genotype settings."""

from __future__ import annotations

import json
import pkgutil
from typing import Any, Dict, List, Optional


__all__ = (
    "SETTINGS",
    "SANITY_CHECK",
    "get_settings",
    "get_sanity_check",
    "load_settings",
)


_SETTINGS_RESOURCE = "data/settings.json"
_SETTINGS_CACHE: Optional[Dict[str, Any]] = None


def load_settings() -> Dict[str, Any]:
    """Read and validate the packaged settings resource."""

    payload = pkgutil.get_data(
        __package__,
        _SETTINGS_RESOURCE,
    )

    if payload is None:
        raise RuntimeError(
            "Packaged settings resource is missing: "
            f"{_SETTINGS_RESOURCE}"
        )

    try:
        settings = json.loads(
            payload.decode("utf-8")
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Unable to decode the packaged settings resource."
        ) from error

    if not isinstance(settings, dict):
        raise RuntimeError(
            "The packaged settings resource must contain "
            "a JSON object."
        )

    if "sanity_check" not in settings:
        raise RuntimeError(
            "The packaged settings resource does not define "
            "'sanity_check'."
        )

    sanity_check = settings["sanity_check"]

    if not isinstance(sanity_check, (bool, str)):
        raise RuntimeError(
            "The packaged 'sanity_check' setting must be "
            "a boolean or a historical boolean string."
        )

    if (
        isinstance(sanity_check, str)
        and sanity_check not in {"True", "False"}
    ):
        raise RuntimeError(
            "The packaged 'sanity_check' string must be "
            "'True' or 'False'."
        )

    return settings


def _publish_settings(
    settings: Dict[str, Any],
) -> None:
    """Publish the historical module-level attributes."""

    globals()["SETTINGS"] = settings
    globals()["SANITY_CHECK"] = settings["sanity_check"]


def get_settings() -> Dict[str, Any]:
    """Return the cached packaged settings."""

    global _SETTINGS_CACHE

    if _SETTINGS_CACHE is None:
        _SETTINGS_CACHE = load_settings()

    _publish_settings(_SETTINGS_CACHE)

    return _SETTINGS_CACHE


def get_sanity_check() -> Any:
    """Return the packaged sanity-check setting unchanged."""

    return get_settings()["sanity_check"]


def __getattr__(name: str) -> Any:
    """Resolve historical public constants on first access."""

    if name == "SETTINGS":
        return get_settings()

    if name == "SANITY_CHECK":
        value = get_sanity_check()
        globals()["SANITY_CHECK"] = value
        return value

    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )


def __dir__() -> List[str]:
    """Include lazy public attributes in module introspection."""

    return sorted(
        set(globals()) | set(__all__)
    )
