"""Tests for the Python 3 string-type compatibility contract."""

from __future__ import annotations

import unittest
from pathlib import Path

from hisatgenotype_modules import (
    hisatgenotype_typing_core,
)
from hisatgenotype_tools import (
    hisatgenotype_extract_cyp_data,
)


MODULES = (
    hisatgenotype_typing_core,
    hisatgenotype_extract_cyp_data,
)


class StringTypeCompatibilityTests(unittest.TestCase):
    """Preserve the historical str-and-bytes behavior."""

    def test_string_type_alias_accepts_str_and_bytes(self) -> None:
        for module in MODULES:
            with self.subTest(module=module.__name__):
                self.assertEqual(
                    module.STRING_TYPES,
                    (str, bytes),
                )

                self.assertIsInstance(
                    "hla",
                    module.STRING_TYPES,
                )

                self.assertIsInstance(
                    b"hla",
                    module.STRING_TYPES,
                )

                self.assertNotIsInstance(
                    123,
                    module.STRING_TYPES,
                )

                self.assertNotIsInstance(
                    None,
                    module.STRING_TYPES,
                )

    def test_runtime_sources_do_not_use_basestring(self) -> None:
        source_root = Path(__file__).resolve().parents[2]

        paths = (
            source_root
            / "hisatgenotype_modules"
            / "hisatgenotype_typing_core.py",
            source_root
            / "hisatgenotype_tools"
            / "hisatgenotype_extract_cyp_data.py",
        )

        for path in paths:
            with self.subTest(path=str(path)):
                source = path.read_text(
                    encoding="utf-8",
                )

                self.assertNotIn(
                    "basestring",
                    source,
                )

                self.assertIn(
                    "STRING_TYPES = (str, bytes)",
                    source,
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
