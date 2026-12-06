#!/bin/bash
# Harbor verifier: runs the feature tests plus a regression subset of the
# repository's own suite, then writes the reward to /logs/verifier/reward.txt.
set -u
mkdir -p /logs/verifier

TEST_DIR="/tests"
if [ ! -f "$TEST_DIR/test_outputs.py" ]; then
    TEST_DIR="$(cd "$(dirname "$0")" && pwd)"
fi
cp "$TEST_DIR/test_outputs.py" /app/repo/tests/test_outputs.py

cd /app/repo
python -m pytest tests/test_outputs.py tests/test_arguments.py tests/test_basic.py tests/test_formatting.py -q \
    > /logs/verifier/pytest-output.log 2>&1
STATUS=$?
tail -n 40 /logs/verifier/pytest-output.log

if [ "$STATUS" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
echo "verifier reward: $(cat /logs/verifier/reward.txt)"
exit 0
