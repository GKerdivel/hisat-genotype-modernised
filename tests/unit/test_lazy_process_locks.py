"""Tests for lazy creation of multiprocessing locks."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

from hisatgenotype_modules import _legacy_cli
from hisatgenotype_tools import hisatgenotype_extract_vars


MODULES = (
    _legacy_cli,
    hisatgenotype_extract_vars,
)


class LazyProcessLockTests(unittest.TestCase):
    """Preserve pool synchronization without import-time locks."""

    def test_process_lock_is_initially_unallocated(self) -> None:
        for module in MODULES:
            with self.subTest(module=module.__name__):
                self.assertIsNone(
                    module._process_lock
                )

    def test_process_lock_is_created_once(self) -> None:
        for module in MODULES:
            with self.subTest(module=module.__name__):
                sentinel_lock = object()
                original_lock = module._process_lock

                try:
                    module._process_lock = None

                    with mock.patch.object(
                        module.multiprocessing,
                        "Lock",
                        return_value=sentinel_lock,
                    ) as lock_factory:
                        first = module._get_process_lock()
                        second = module._get_process_lock()

                    self.assertIs(first, sentinel_lock)
                    self.assertIs(second, sentinel_lock)
                    lock_factory.assert_called_once_with()
                finally:
                    module._process_lock = original_lock

    def test_pool_receives_the_lazy_shared_lock(self) -> None:
        for module in MODULES:
            with self.subTest(module=module.__name__):
                sentinel_lock = object()
                sentinel_pool = object()
                original_lock = module._process_lock

                try:
                    module._process_lock = None

                    with (
                        mock.patch.object(
                            module.multiprocessing,
                            "Lock",
                            return_value=sentinel_lock,
                        ) as lock_factory,
                        mock.patch.object(
                            module.multiprocessing,
                            "Pool",
                            return_value=sentinel_pool,
                        ) as pool_factory,
                    ):
                        result = module._create_process_pool("3")

                    self.assertIs(result, sentinel_pool)

                    lock_factory.assert_called_once_with()

                    pool_factory.assert_called_once_with(
                        3,
                        initializer=module.init,
                        initargs=(sentinel_lock,),
                    )
                finally:
                    module._process_lock = original_lock

    def test_worker_initializer_installs_shared_lock(self) -> None:
        for module in MODULES:
            with self.subTest(module=module.__name__):
                sentinel_lock = object()
                had_lock = hasattr(module, "lock")
                previous_lock = getattr(
                    module,
                    "lock",
                    None,
                )

                try:
                    module.init(sentinel_lock)

                    self.assertIs(
                        module.lock,
                        sentinel_lock,
                    )
                finally:
                    if had_lock:
                        module.lock = previous_lock
                    else:
                        delattr(module, "lock")

    def test_sources_have_no_eager_lock_assignment(self) -> None:
        source_root = Path(__file__).resolve().parents[2]

        paths = (
            source_root
            / "hisatgenotype_modules"
            / "_legacy_cli.py",
            source_root
            / "hisatgenotype_tools"
            / "hisatgenotype_extract_vars.py",
        )

        for path in paths:
            with self.subTest(path=str(path)):
                source = path.read_text(
                    encoding="utf-8",
                )

                self.assertNotIn(
                    "l = multiprocessing.Lock()",
                    source,
                )

                self.assertNotIn(
                    "initargs=(l,)",
                    source,
                )

                self.assertIn(
                    "def _get_process_lock():",
                    source,
                )

                self.assertIn(
                    "def _create_process_pool(processes):",
                    source,
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
