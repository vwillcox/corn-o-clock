#!/usr/bin/env bash
# Copies everything in device/ onto the Pico W's filesystem and resets it.
# Usage: tools/deploy.sh [serial-port]   (default: /dev/ttyACM0)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PORT="${1:-/dev/ttyACM0}"
MPREMOTE="$PROJECT_DIR/.venv/bin/mpremote"

cd "$PROJECT_DIR"

echo "Deploying to $PORT ..."

for f in device/*.py; do
  echo "  copying $(basename "$f")"
  "$MPREMOTE" connect "$PORT" fs cp "$f" ":$(basename "$f")"
done

echo "  copying phew/ library"
"$MPREMOTE" connect "$PORT" fs mkdir :phew 2>/dev/null || true
for f in device/phew/*.py; do
  "$MPREMOTE" connect "$PORT" fs cp "$f" ":phew/$(basename "$f")"
done

echo "Resetting board..."
"$MPREMOTE" connect "$PORT" reset

echo "Done."
