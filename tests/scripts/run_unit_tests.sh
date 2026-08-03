#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(
  cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &&
  pwd -P
)"

SOURCE_ROOT="$(
  cd -- "$SCRIPT_DIR/../.." &&
  pwd -P
)"

TEST_PYTHON="${TEST_PYTHON:-python3}"

cd /

env -u PYTHONPATH \
  "$TEST_PYTHON" \
  "$SOURCE_ROOT/tests/unit/test_runtime_contract.py"
