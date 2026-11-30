# Logbook — thread

Reverse-chronological. Newest entry on top. One entry per task that touches the **Thread** network / border routers.
See `../../LOGBOOK.md` for the project-wide log.

## 2026-11-30 — Investigation: MR5U in RCP mode + host OTBR for NAT64
The SMLIGHT UI offers radio mode "Matter over Thread" (RCP, the OTBR runs on a host) next to the current "Thread+OTBR on device". homelab-notebook's nixpkgs has
`services.openthread-border-router` (options: radio.{url,device,baudRate,flowControl,extraDevices,urlQueryString}, backboneInterfaces, rest, web, extraArgs…) and the
package `openthread-border-router-0-unstable-2025-06-12`, built with `OTBR_NAT64`, `OTBR_DNS_UPSTREAM_QUERY`, `OTBR_BORDER_ROUTING`, `OTBR_SRP_ADVERTISING_PROXY` = TRUE.
So a host OTBR on the laptop could provide NAT64. Not done; awaiting the user's decision.

## 2026-11-30 — Can the tado devices reach the internet without the Apple TV's NAT64? No
The OMR prefix is a ULA, so it isn't internet-routable over native IPv6. tado cloud hostnames have no AAAA records (via DoH), so IPv6-only can't reach them. The UniFi API shows no NAT64/DNS64 feature.
NAT64 has to come from a Thread BR: today the Apple TV, or a tado Bridge X.

## 2026-11-30 — Route pin removed; Apple TV dependency audit
Pin removed (user: no custom routing). Nodes 7/10 are unreachable again via ECMP, and the tado app shows no devices. The MR5U offers no NAT64. Added the "What depends on the Apple TV" table to the README.

## 2026-11-30 — MR5U = primary BR for LAN→Thread
homelab-notebook now pins the OMR route to the MR5U (`thread-route-pin.timer`) instead of using ECMP over both BRs. Reason: Tailscale on the Apple TV breaks its forwarding,
and today's reboots had wiped the manual pin, so nodes 7 and 10 went down. Thread network, leader and pairings are unchanged. All 6 tado devices resubscribed.

## 2026-11-29 — MR5U back after power-cycle
`/node/state` = router, 2 active routers, leader = Apple TV (router 28); all 6 tado children attached to the Apple TV router (0x7000), none on the MR5U.
The 11-28 metric-50 route via the MR5U is still in place and works (Matter resubscribed through it).

## 2026-11-29 — MR5U offline 03:48 → tado Matter nodes offline 03:50–03:53
Thread traffic was pinned to the MR5U on 11-28, so its outage took all Matter/Thread nodes with it (CASE timeouts). Power-cycle the MR5U.

## 2026-11-28 — Apple TV BR stopped forwarding (Tailscale on tvOS); traffic pinned to MR5U
The Apple TV was still the Thread leader, and the MR5U a router (`/node` 2 routers, partition unchanged). The Apple TV advertised the OMR route but looped inbound packets back to
UniFi. Temporary metric-50 route on homelab-notebook via the MR5U (`fe80::90da:72ff:fefa:b910`). Details: matter LOGBOOK. Shows the second BR's value: HA
recovered without the Apple TV.

## 2026-11-24 — HA OTBR integration added for the SLZB-MR5U
At the user's request: HA UI, add `otbr` with URL `http://192.168.11.121:8080` → "Created configuration". OTBR unchanged after
(`MyHome1662126353`, rloc 0xe000, router, same partition). HA Thread panel: preferred `MyHome1662126353`, 2 BRs (Living Room + SLZB-MR5U).
SMLIGHT discovery for the MR5U left un-added.

## 2026-11-24 — SLZB-MR5U added as 2nd Thread border router (joined Apple network)
Found the new SLZB-MR5U at `192.168.11.121` (mDNS `_slzb-06._tcp`), SLZB-OS v3.2.6.dev3, 2× EFR32MG24 both on Zigbee fw.
Baseline first (Mac + wired homelab-notebook pings to the 6 tado nodes, matter-server 7-day counts). Web UI Mode → **Radio 2 →
"Thread+OTBR running on device"** (needed `window.confirm=()=>true`; flashed RCP fw 20251218). OTBR immediately formed its own
`OpenThread-ESP` network as leader → `PUT /node/state "disable"`, pushed HA's preferred (Apple, iOS-synced) dataset with
`tools/push_dataset.py` (name check `MyHome1662126353`, TLV never printed), `"enable"` → child 30 s → router 0xe000 at ~2 min, LQ 3/3
to the Apple TV. `_meshcop` now lists 2 BRs; homelab-notebook got an ECMP OMR route via both. Reboot test: back as router in ~10 s,
dataset persisted; 10/150 ping loss during the reboot. After-measurement within noise (all children still on the Apple TV); Office
TRV loss 13.3 % → 1.7 %. Radio 1 (Zigbee) untouched. HA `otbr` integration not added. Details + table: README.
