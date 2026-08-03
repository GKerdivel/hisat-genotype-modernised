"""Lazy access to packaged runtime version information."""

from __future__ import annotations

import pkgutil
from typing import Dict, List, Tuple


__all__ = (
    "LEGACY_RUNTIME_VERSION",
    "HISAT2_RUNTIME_VERSION",
    "get_runtime_version",
)


_VERSION_RESOURCES: Dict[str, Tuple[str, str]] = {
    "LEGACY_RUNTIME_VERSION": (
        "VERSION",
        "HISAT-genotype",
    ),
    "HISAT2_RUNTIME_VERSION": (
        "HISAT2_VERSION",
        "HISAT2",
    ),
}

_VERSION_CACHE: Dict[str, str] = {}


def _load_packaged_version(
    filename: str,
    component: str,
) -> str:
    """Read one packaged version resource."""

    resource_name = f"data/{filename}"

    payload = pkgutil.get_data(
        __package__,
        resource_name,
    )

    if payload is None:
        raise RuntimeError(
            f"Packaged {component} version resource "
            f"is missing: {resource_name}"
        )

    try:
        version = payload.decode("utf-8").strip()
    except UnicodeDecodeError as error:
        raise RuntimeError(
            f"Unable to decode the packaged {component} "
            "version resource."
        ) from error

    if not version:
        raise RuntimeError(
            f"The packaged {component} version resource "
            "is empty."
        )

    return version


def get_runtime_version(name: str) -> str:
    """Return one cached runtime version attribute."""

    if name not in _VERSION_RESOURCES:
        raise KeyError(
            f"Unknown runtime version attribute: {name}"
        )

    if name not in _VERSION_CACHE:
        filename, component = _VERSION_RESOURCES[name]

        _VERSION_CACHE[name] = _load_packaged_version(
            filename=filename,
            component=component,
        )

    value = _VERSION_CACHE[name]
    globals()[name] = value

    return value


def __getattr__(name: str) -> str:
    """Resolve historical public constants on first access."""

    if name in _VERSION_RESOURCES:
        return get_runtime_version(name)

    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )


def __dir__() -> List[str]:
    """Include lazy public attributes in module introspection."""

    return sorted(
        set(globals()) | set(__all__)
    )
