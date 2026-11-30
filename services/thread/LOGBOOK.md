# Logbook — thread

Reverse-chronological. Newest entry on top. One entry per task that touches the **Thread** network / border routers.
See `../../LOGBOOK.md` for the project-wide log.

## 2026-11-30 — Apple TV + Tailscale: controlled A/B test (in progress)
Method: from casaos, temporary `/128` routes for each tado address via the Apple TV link-local `fe80::189f:c96:5398:f346`, 10 pings each, routes removed
right after (script pattern: `ip -6 route add <addr>/128 via <atv ll> dev enp3s0 metric 1`). casaos has no tcpdump. Addresses come from `avahi-browse -rpt _matter._tcp`
on homelab-notebook (avahi is there since the OTBR module). The Office TRV was re-paired by the user (HA **node 11** from 22:43; node 9 is stale and should be deleted in HA).
| Apple TV Tailscale state | via Apple TV |
|---|---|
| off (baseline) | 5/5 nodes, 0 % loss |
| connected, subnets off, DNS off, no exit node | 5/5, 0 % |
| + Use Tailscale subnets | 5/5, 0 % (casaos advertises only IPv4 subnets) |
| + Use Tailscale DNS | **6/6** (incl. node 11), 0 %; also 6/6 via the laptop BR; all HA nodes subscribed |
| + exit node (a friend's server in Brazil), "Allow local network access" off | **6/6, 0 %** |
**Couldn't reproduce:** no Tailscale setting broke the Apple TV's LAN→Thread forwarding in this fresh state (Apple TV just re-plugged, the laptop as leader and its OMR prefix in use). Earlier failures (11-28, today 19:58–22:18) had the Apple TV as leader publishing `fde9:b6c5:757::/64`, after hours of uptime. Can't see the exit-node choice from the tailnet (the friend's node isn't visible to tag:claude). Exit node off again: 6/6, 0 %. The user chose not to run a long-term probe. Side finding: casaos keeps only one RIO route into Thread (the last advertiser wins), so its path flips between the BRs.

## 2026-11-30 — Apple TV unplugged: laptop OTBR failover verified; Office TRV re-pair via tado
The user is re-pairing the Office TRV (node 9, which dropped from HA at 21:59) in the tado app; two attempts failed while the Apple TV was up. Logs: the device at `0x6c03` with NoAck storms was the
user's iPhone on Thread (it talked to 3 TRVs on :5540), not the TRV. Likely cause: tado pairing needs cloud access via NAT64, which was the Apple TV's (broken forwarding).
Apple TV unplugged at 22:18: laptop leader at 22:19:41, NAT64 Active at 22:19:52, 7 children, SRP has HA nodes 2/3/7/8/10 + 4-5 `_matterc` (commissionable) records, and all 5
re-subscribed in HA by ~22:22. NAT64 counters: 123/121 UDP packets 4→6/6→4. Pi-hole check (the user asked whether the Apple TV's Tailscale DNS could be the cause): tado domains aren't
in gravity and aren't blocked (only datadoghq telemetry is). The Apple TV (`100.81.174.65`) made **zero** Pi-hole queries in 7 days, so its DNS never went through Pi-hole.

## 2026-11-30 — Laptop OTBR (NAT64) on the SLZB-MR5U radio, replacing the SLZB on-device OTBR
Goal: keep Thread internet (tado app/cloud) working if the Apple TV leaves. The SLZB-OS OTBR has no NAT64; ot-br-posix does.
- New `hosts/homelab-notebook/nixos/openthread.nix` (+ flake import): `services.openthread-border-router` (backbone lan0, radio `spinel+hdlc+uart:///run/otbr-rcp/tty?uart-baudrate=460800`),
  socat `otbr-rcp-bridge` to `192.168.11.121:7638`, `ot-ctl nat64 enable` at start, `networking.nat` for 192.168.255.0/24, NM `ipv6.route-metric=300`.
- MR5U: stopped z2m, `PUT /node/state "disable"`, switched radio 2 to RCP with `api2?action=16` (idx=1, mode=2, no reflash), rebooted the ESP; 7638 open, z2m resumed.
- Pushed the Apple dataset (`push_dataset.py`, which now takes a URL and defaults to the laptop), `thread start`: child, then router (0x6c00) in ~70 s, same partition 1098299111, leader still the Apple TV.
- Found that NM's RA route (metric 105) beat wpan0, so I added the metric setting. HA `otbr` entry URL → `http://127.0.0.1:8081` (backup `core.config_entries.bak-pre-otbr-20261130`).
- Verified: all 6 Matter nodes `Subscription succeeded` (node 10 on the 2nd try). NAT64 is on standby (Apple's prefix present). **Not yet tested: failover with the Apple TV unplugged.**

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
