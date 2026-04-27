#!/usr/bin/env bash
# Start MQTT broker, MQTT bridge, and Django dev server.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then
  echo "Create a venv and install requirements first: python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi
# shellcheck source=/dev/null
source .venv/bin/activate

python manage.py runmqttbroker &
BROKER_PID=$!
sleep 0.5
python manage.py runmqttbridge &
BRIDGE_PID=$!
cleanup() {
  kill "$BRIDGE_PID" 2>/dev/null || true
  kill "$BROKER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
# Django defaults to 127.0.0.1:8000 (localhost only). Use 0.0.0.0 so other hosts on the LAN can reach HTTP.
# Override: ./start_dev.sh 0.0.0.0:9000
BIND="${1:-0.0.0.0:8000}"
python manage.py runserver "$BIND"
