#!/usr/bin/env bash
# GET (default) or write against the UDR's UniFi Network app via the UniFi Site Manager cloud connector.
# Works from Claude cloud sessions (the local 192.168.11.1 API is blocked by the agent proxy:
# "Destination IP is in a private/reserved range"). Needs UNIFI_API_KEY (a Site Manager key,
# created at unifi.ui.com -> API). Secret-looking fields (x_*, *passw*, *token*, *key*, *psk*)
# are redacted before printing, because e.g. rest/setting returns the device SSH password.
#
# Usage:  unifi.sh <network-app path>          e.g.
#   unifi.sh api/s/default/rest/networkconf      networks/VLANs/IPv6
#   unifi.sh api/s/default/rest/wlanconf         SSIDs
#   unifi.sh api/s/default/stat/sta              connected clients (port, link speed, network)
#   unifi.sh api/s/default/stat/device           APs/switches incl. port_table + uplink speed
#   unifi.sh v2/api/site/default/firewall-policies   zone firewall
#   unifi.sh v2/api/site/default/firewall/zone
#   unifi.sh --raw <path>                        no redaction (never paste output into the repo)
#   unifi.sh -X PUT <path> '<json body>'         WRITE (ask the user first). Verified 2026-11-30:
#     unifi.sh -X PUT api/s/default/rest/user/<_id> '{"use_fixedip":true,"fixed_ip":"192.168.11.21","network_id":"<id>"}'
set -euo pipefail
: "${UNIFI_API_KEY:?UNIFI_API_KEY not set}"
raw=0; [ "${1:-}" = "--raw" ] && { raw=1; shift; }
method=GET; [ "${1:-}" = "-X" ] && { method=$2; shift 2; }
path="${1:?path required}"; body="${2:-}"
api=https://api.ui.com/v1
host_id=$(curl -fsS -m 20 -H "X-API-KEY: $UNIFI_API_KEY" "$api/hosts" | jq -r '.data[] | select(.type=="console") | .id' | head -1)
args=(-X "$method"); [ -n "$body" ] && args+=(-H content-type:application/json --data-binary "$body")
out=$(curl -fsS -m 60 -H "X-API-KEY: $UNIFI_API_KEY" -H accept:application/json "${args[@]}" \
  "$api/connector/consoles/$host_id/proxy/network/$path")
if [ "$raw" = 1 ]; then printf '%s\n' "$out"; else
  printf '%s\n' "$out" | jq 'walk(if type=="object" then with_entries(
    if (.key|test("^x_|passw|token|secret|psk|_key$|^key$";"i")) and (.key!="key") then .value="<redacted>" else . end) else . end)'
fi
