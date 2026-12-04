#!/usr/bin/env bash
# Harbor verifier entrypoint. Scores are the dimensionless values 1 and 0.
# Harbor reads /logs/verifier/reward.txt.
# See docs/adr/0004-harbor-task-package.md.
# QCBENCH_PYTHON, QCBENCH_TESTS_FILE, and QCBENCH_REWARD_DIR override
# the Harbor paths when the local validate gate runs this script.
set -euo pipefail

py="${QCBENCH_PYTHON:-python}"
tests_file="${QCBENCH_TESTS_FILE:-/tests/test_outputs.py}"
reward_dir="${QCBENCH_REWARD_DIR:-/logs/verifier}"
mkdir -p "$reward_dir"

if "$py" -m pytest "$tests_file" --strict-markers -p no:cacheprovider -q; then
  printf '1\n' > "$reward_dir/reward.txt"
else
  printf '0\n' > "$reward_dir/reward.txt"
fi
