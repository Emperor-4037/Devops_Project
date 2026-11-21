#!/usr/bin/env bash
set -euo pipefail

HOST="${1:?host required}"
SERVICE="${2:?service required}"
STATE="${3:?state required}"
OUTPUT="${4:-}"
TIMESTAMP="${5:-}"

# Only escalate CRITICAL service states to the agent.
if [[ "$STATE" != "CRITICAL" ]]; then
    exit 0
fi

URL="${AIOPS_AGENT_URL:-http://127.0.0.1:8000/alert}"

PAYLOAD=$(HOST="$HOST" SERVICE="$SERVICE" STATE="$STATE" OUTPUT="$OUTPUT" TIMESTAMP="$TIMESTAMP" \
    python3 -c 'import json, os
print(json.dumps({
    "host": os.environ["HOST"],
    "service": os.environ["SERVICE"],
    "state": os.environ["STATE"],
    "output": os.environ["OUTPUT"],
    "timestamp": os.environ["TIMESTAMP"],
}))')

curl -fsS --max-time 10 -X POST "$URL" \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD"
