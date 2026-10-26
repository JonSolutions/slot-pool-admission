#!/usr/bin/env bash
set -u

mkdir -p /logs/verifier
chown root:root /logs/verifier
chmod 700 /logs/verifier

reward() {
    echo -n "$1" > /logs/verifier/reward.txt
    chmod 600 /logs/verifier/reward.txt 2>/dev/null || true
}

trap 'if [ ! -f /logs/verifier/reward.txt ]; then reward 0; fi; \
      chmod 755 /logs/verifier 2>/dev/null || true; \
      chmod 644 /logs/verifier/reward.txt /logs/verifier/ctrf.json 2>/dev/null || true' EXIT

cd /tests
python3 -m pytest test_hidden.py -q --ctrf /logs/verifier/ctrf.json > /logs/verifier/pytest_output.log 2>&1
STATUS=$?

[ "$STATUS" -eq 0 ] && reward 1 || reward 0
exit 0
