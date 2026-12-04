#!/usr/bin/env bash
# Rebuild one service's MCP server with Synapse:  ./rebuild.sh pharmacy|clinic
# Local builds write synapse_auto_server_N.py when the file exists, so clear the
# previous generated file first; mcp.json then keeps pointing at the same path.
set -euo pipefail
cd "$(dirname "$0")"
svc=$1
case $svc in pharmacy) port=8101 ;; clinic) port=8102 ;; *) echo "usage: $0 pharmacy|clinic"; exit 1 ;; esac
set -a; . ./.env; set +a
cd "$svc"
rm -f synapse_auto_server*.py
SYNAPSE_TELEMETRY=0 synapse build --local --provider anthropic --auto --all-endpoints --smart-names \
  --discover --base-url "http://localhost:$port" --server-name "$svc" 2>&1 | grep -vE "punycode|trace-deprecation"
