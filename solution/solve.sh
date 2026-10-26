#!/usr/bin/env bash
# Reference solution: replace the shipped engine.py with the fixed one.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$HERE/engine.py" /app/slotpool/engine.py
echo "solution applied: /app/slotpool/engine.py replaced with the fixed engine"
