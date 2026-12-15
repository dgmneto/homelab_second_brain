# Logbook — homelab (project-wide)

Reverse-chronological. Newest entry on top. One entry per task that touches the homelab — what
changed, why, commands run on the server, and the verified outcome. Per-service detail also goes in
the matching `services/<svc>/LOGBOOK.md`.

## 2026-12-15 — T3 Code agents get full control of homelab-notebook
At the owner's request: passwordless sudo for `t3code`, unit sandboxing removed, `restartIfChanged = false` (so an agent's own switch can't
kill it), and host deploy instructions for the agents at `/etc/t3code/AGENTS.md`. Verified root through T3 on Claude and Codex.
Detail in `services/t3code/LOGBOOK.md`.

## 2026-12-14 — T3 Code: Codex on the owner's ChatGPT plan, updated to 0.177.4
Codex installed for the t3code user and logged in via device code (owner approved). Updated from nixpkgs' 0.165 to upstream's latest
static release 0.177.4. Verified through a T3 thread. Detail in `services/t3code/LOGBOOK.md`.

## 2026-12-13 — T3 Code server on homelab-notebook (new service `t3code`)
The owner asked for T3 Code on the NixOS server with their Claude Code subscription, server only and no UI. New `t3code.nix`: `t3 serve` as
unprivileged user `t3code` on tailnet-only :3773, a server-only package (no Electron), and claude-code signed in on the owner's Claude Pro
plan (OAuth code pasted back by the owner). Verified with a T3 thread on `claudeAgent` that replied. Detail in `services/t3code/`.

## 2026-12-09 — Agent browser: phone access over the tailnet
`http://homelab-notebook.tailaec82a.ts.net:6080/vnc.html` via `tailscale serve`, gated to the owner's Tailscale login. Detail in
`services/browser/LOGBOOK.md`.

## 2026-12-09 — Agent browser on homelab-notebook (new service `browser`)
New `browser.nix`: headed Google Chrome 155 as user `browser` in a headless sway session on the Intel GPU. CDP is on
`127.0.0.1:9333`, noVNC on `127.0.0.1:6081`, with a persistent profile, PipeWire and desktop fonts. Deployed with no Hermes/HA restarts.
Verified with `services/browser/tools/fpcheck.py`: webdriver false, real Intel WebGL, window = screen. FamilySearch (Imperva-blocked
for Hermes' headless Chromium) loads normally. Hermes is not pinned to it (that would restart the gateway): use
`/browser connect`. Detail in `services/browser/LOGBOOK.md` and `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-12-02 — Pi-hole: Flow Free ads investigation (no change)
All of Flow Free's ad-SDK lookups were blocked by Pi-hole at launch; visible ads are cached creatives (or seen off
Wi-Fi — Tailscale global nameserver still unset). Detail in `services/pihole/LOGBOOK.md`.

## 2026-12-02 — Rack case (homelab-notebook): fan from measurement, pre-print review fixes
Adversarial review before the full tray print. Fan body modelled from the user's measurement; exhaust slots, lid posts and lid clearance fixed. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-12-02 — Home Assistant: SimpliSafe integration enabled (Nix deps deployed)
Added `simplisafe` to HA `extraComponents` and deployed to homelab-notebook. The config entry still has to be created
by the user in the UI (OAuth code paste). Detail in `services/homeassistant/LOGBOOK.md`.

## 2026-12-02 — Rack case (homelab-notebook): fan exhaust slots 5 mm lower
Last fit fix from the tray_rig test print. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-12-01 — Loft blinds switch: only "down" works (z2m)
The Hue switch module fell back to single_rocker mode around 11-27; re-writing `device_mode: dual_push_button` (sleepy device, retry loop). Detail: services/z2mqtt/LOGBOOK.md.

## 2026-12-01 — Zigbee OTA babysitting (homelab-notebook z2m)
Updated 4 ZBMINIL2 switches one at a time (4110→4354, about 74 min each). The Hue blinds switch is a sleepy device: its scheduled OTA ran by itself
04:54–05:15. All done. Detail: services/z2mqtt/LOGBOOK.md.

## 2026-11-30 — Entry Hall/Ligths (ZBMINIL2) re-paired via 10 wall-switch toggles
Orphaned again (commands `Delivery failed`, two OTA attempts got no response). The user's breaker cycle gave no rejoin. I opened permit_join via MQTT, and the user toggled the wall switch 10×:
it joined and configured at 23:07:23, then **left at 23:07:33** (the reset finished after the early rejoin). I reopened permit_join: it joined fresh, the interview and configure succeeded,
permit_join closed. `/get` answers: state OFF, LQI 120, fw 4110, update 4354 available ("reduce unexpected disconnections"). Seen at the same time: 3 concurrent OTA updates on other
ZBMINIL2s (`…100eda`, `…175f3c`, Guest Room/Lights aborted), each ~75 min.

## 2026-11-30 — Office TRV: stale node 9 removed, dashboard repointed to node 11
The user factory-reset and re-paired the Office TRV with every controller; it is HA **node 11** (Thread host `16CDB531E0C282AC`). HA put node 11 on the same device as node 9
(the serial matched). With HA stopped: matter-server ws `remove_node` 9 (removed; RemoveFabric failed as expected, since the device was reset). Then deleted node 9's 8 entities and its
identifier from `.storage` (backups `*.bak-pre-node9-20261130`), and changed the dashboard's `climate.smart_radiator_thermostat_x_2` (2 refs) → `climate.office_office_trv`.
Verified: the device has only the node 11 entities; no dashboard reference is missing; `climate.office_office_trv` = heat. A sweep with the Apple TV's exit node off: 6/6 at 0 % via the Apple TV and the laptop BR.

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
**Couldn't reproduce:** no Tailscale setting broke the Apple TV's LAN→Thread forwarding in this fresh state (Apple TV just re-plugged, the laptop as leader and its OMR prefix in use). Earlier failures (11-28, today 19:58–22:18) had the Apple TV as leader publishing `fde9:b6c5:757::/64`, after hours of uptime. Can't see the exit-node choice from the tailnet (the friend's node isn't visible to tag:claude). Side finding: casaos keeps only one RIO route into Thread (the last advertiser wins), so its path flips between the BRs.

## 2026-11-30 — Apple TV unplugged: laptop OTBR failover verified; Office TRV re-pair via tado
The user is re-pairing the Office TRV (node 9, which dropped from HA at 21:59) in the tado app; two attempts failed while the Apple TV was up. Logs: the device at `0x6c03` with NoAck storms was the
user's iPhone on Thread (it talked to 3 TRVs on :5540), not the TRV. Likely cause: tado pairing needs cloud access via NAT64, which was the Apple TV's (broken forwarding).
Apple TV unplugged at 22:18: laptop leader at 22:19:41, NAT64 Active at 22:19:52, 7 children, SRP has HA nodes 2/3/7/8/10 + 4-5 `_matterc` (commissionable) records, and all 5
re-subscribed in HA by ~22:22. NAT64 counters: 123/121 UDP packets 4→6/6→4. Pi-hole check (the user asked whether the Apple TV's Tailscale DNS could be the cause): tado domains aren't
in gravity and aren't blocked (only datadoghq telemetry is). The Apple TV (`100.81.174.65`) made **zero** Pi-hole queries in 7 days, so its DNS never went through Pi-hole.

## 2026-11-30 — Thread: laptop OTBR (NAT64) on the SLZB-MR5U radio, replacing the SLZB on-device OTBR
Goal: keep Thread internet (tado app/cloud) working if the Apple TV leaves. The SLZB-OS OTBR has no NAT64; ot-br-posix does.
- New `hosts/homelab-notebook/nixos/openthread.nix` (+ flake import): `services.openthread-border-router` (backbone lan0, radio `spinel+hdlc+uart:///run/otbr-rcp/tty?uart-baudrate=460800`),
  socat `otbr-rcp-bridge` to `192.168.11.121:7638`, `ot-ctl nat64 enable` at start, `networking.nat` for 192.168.255.0/24, NM `ipv6.route-metric=300`.
- MR5U: stopped z2m, `PUT /node/state "disable"`, switched radio 2 to RCP with `api2?action=16` (idx=1, mode=2, no reflash), rebooted the ESP; 7638 open, z2m resumed.
- Pushed the Apple dataset (`push_dataset.py`, which now takes a URL and defaults to the laptop), `thread start`: child, then router (0x6c00) in ~70 s, same partition 1098299111, leader still the Apple TV.
- Found that NM's RA route (metric 105) beat wpan0, so I added the metric setting. HA `otbr` entry URL → `http://127.0.0.1:8081` (backup `core.config_entries.bak-pre-otbr-20261130`).
- Verified: all 6 Matter nodes `Subscription succeeded` (node 10 on the 2nd try). NAT64 is on standby (Apple's prefix present). **Not yet tested: failover with the Apple TV unplugged.**

## 2026-11-30 — Investigation: remote OTBR on homelab-notebook for NAT64
Feasible: nixpkgs' OTBR module/package has NAT64 compiled in, and the MR5U supports RCP mode. Details in services/thread/LOGBOOK. No change made.

## 2026-11-30 — Investigation: internet for Thread devices without the Apple TV
No: the OMR prefix is a ULA, tado cloud is IPv4-only (no AAAA), and the UDR has no NAT64. Details in services/thread.

## 2026-11-30 — Removed the thread-route-pin service (user didn't want custom routing); Apple TV dependency audit
At the user's request, removed `thread-route-pin` from `home-automation.nix`, deployed (switch OK), and deleted the metric-50 route; the ECMP RA route is back.
After restarting matter-server, nodes 2/3/8/9 subscribed but **7 + 10 did not**: the devices hashed to the Apple TV are unreachable again, and the user reports the tado
app shows no devices. That's the Apple TV-forwarding symptom (tailnet shows `apple-tv` online). The MR5U has no NAT64 option (SMLIGHT UI fw v3.2.6.dev3, no OTBR REST endpoint).
Apple TV dependency table added to services/thread/README.md.

## 2026-11-30 — Thread: SLZB-MR5U made the primary BR for HA (permanent route pin)
The user pointed out that the MR5U is the dedicated BR, so routing through it isn't a temporary stopgap. New NixOS `thread-route-pin` service + 30 s timer
(`home-automation.nix`): pins `fde9:b6c5:757::/64` via the MR5U link-local at metric 50 while its OTBR `/node/state` is router/leader, and unpins otherwise.
Deployed (box backup `home-automation.nix.bak-pre-threadpin-20261130`; diff before deploy: only the known hermes.nix drift), then restarted matter-server.
All 6 nodes `Subscription succeeded`; all 6 `climate.*` entities `heat` in HA (Guest + Loft back). No change to the Thread network or pairings.
Docs: the thread README now has a "primary BR" section; the matter runbook stopgap was replaced by the pin.

## 2026-11-30 — Rack case (homelab-notebook): slimmer tray_rig test print
tray_rig.stl cut from 58 to 34 cm3. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-11-30 — Rack case (homelab-notebook): fan raised 6.5 mm
Fan now sits a fan height higher, bottom level with the board top. The west floating lid posts are shortened to clear it. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-11-30 — Rack case (homelab-notebook): SSD diagonal, tray_rig test print
SSD set diagonally between standoffs H4/H5 so the SATA end reaches the ribbon. tray_rig.stl rebuilt with all of today's fixes. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-11-30 — Rack case (homelab-notebook): thinner fan posts, no pins on H1/H2
Applied test-print feedback to the 3D-printed case; SSD diagonal position pending user choice. Detail in `hosts/homelab-notebook/LOGBOOK.md`.

## 2026-11-30 — Investigation: which HA devices need attention
Read-only, from `.storage` registries + the latest recorder state per entity, grouped by device (python via `nix-shell -p python3`; the box has no `jq`).
- **Guest Room TRV (node 7) and Loft Bedroom TRV (node 10) are fully unavailable.** matter-server logs `Unable to establish CASE session`. The Apple TV
  is still online on Tailscale, and the ECMP pin to the MR5U from 11-28 is gone (today's reboots wiped it), so the 11-28 cause is back. Re-adding the pin was blocked
  by the session's permission classifier. It's left for the user, see services/matter LOGBOOK.
- Sonos Beam "Living Room": unavailable since 2026-11-28 15:11, and absent from UniFi `stat/alluser` (166 clients), so it's probably powered off or disconnected.
- Expected or cosmetic: Small Room TRV frozen ep-1 humidity sensor (known, delete it); Tapo C225 PTZ buttons; iPhone motion sensors; Octopus saving
  sessions; the cast TV is off. The UDR's Protect storage/recording sensors and 9 Front Garden camera entities are unavailable (not investigated).
  Three stale HACS `restart_required` repairs are still active (dismiss them in Settings → Repairs).

## 2026-11-30 — homelab-notebook moved to a USB Ethernet dongle; .21 reservation + `lan0` name
The user plugged in a USB Ethernet dongle (ASIX AX88179B, `cdc_ncm`, MAC `ec:1a:c3:3f:13:17`). The link itself was fine (1 Gbps, 0 errors), but the box
got `192.168.11.159`: the `.21` reservation was on the old NIC's MAC. That broke HA → matter-server (`ws://.21:5580`), the ha/z2m/hermes `*.intern`
proxies, LAN Pi-hole DNS and the backup to casaos (`nbbackup` key is `from="192.168.11.21"`, so Permission denied). Fixes, with the user's OK:
moved the UniFi reservation to the new MAC through the cloud connector (first write; `unifi.sh` now takes `-X PUT <path> <json>`). Added a
MAC-matched link rule naming the dongle `lan0`. Pointed matter-server `primary-interface` and HA `core.network` at `lan0`. Deployed and rebooted.
Verified: `lan0` holds .21, 1000 Mb/s; all services active; matter subscriptions OK; HA/z2m 200 and hermes 302 via nginxIntern; Pi-hole answers
and blocks from casaos; homelab-backup and hermes→casaos SSH work. Docs updated (host/unifi/matter/HA READMEs, notes/lan-ipv6.md).

## 2026-11-29 — Root cause: Tailscale global nameserver missing (no Pi-hole off home Wi-Fi)
Proved Pi-hole itself is correct: of 330 domains the iPhone resolved via Pi-hole since 10:15, 0 are on HaGeZi
Pro (230,523 `||domain^` entries checked, parent-domain matching). Home blocking 40–47%/h (19–20h).
Bug: `tailscale dns status` (cloud node) → "no resolvers configured" — tailnet has no global nameserver, so
with Tailscale on and off home Wi-Fi the phone uses carrier DNS. Pi-hole saw the iPhone's tailnet IP only
10-28→10-30 and 11-28 23:33–23:55; today 12–19h (away) ~9 queries/h total. Proton VPN "fixes" it because
iOS runs one VPN at a time and Proton's NetShield blocks. Fix is in the admin console (user): DNS → global
nameserver `100.67.47.127` (+ `94.140.14.14` fallback) + Override DNS servers. READMEs updated.

## 2026-11-29 — MR5U power-cycled by user → Zigbee + Matter recovered
User power-cycled the SLZB-MR5U ~20:37. z2m `zigbee-herdsman started (resumed)` 20:38:29, 0 `Delivery failed` after; 0 MQTT entities unavailable by 20:39.
Thread: MR5U back as router, all 6 tado children on the Apple TV router. matter-server resubscribed nodes 2+3 by itself but had **given up** on 7–10
at ~20:20 (30-min limit), so ran `sudo systemctl restart matter-server` 20:45:55 → 6/6 `Subscription succeeded` by 20:47. Remaining unavailable
are the older unrelated groups (UniFi Protect, Sonos, iPhone, pet camera, Octopus) + 2 TRV humidity sensors. z2m README runbook updated.

## 2026-11-29 — Investigation: everything unavailable in HA = SLZB-MR5U offline
171 entities went unavailable at 03:48–03:53 GMT: all 130 MQTT (Zigbee) + the tado Matter/Thread ones. Single cause: the **SLZB-MR5U
(`192.168.11.121`) dropped off the LAN** at 03:48 (z2m `read ETIMEDOUT`, then `EHOSTUNREACH`, 2311 restarts by 19:40; ARP INCOMPLETE,
no ping/80/6638/8080). UniFi: client `92:da:72:fa:b9:10` last seen 04:09–04:14 UTC on `Office` (U6IW) port 1 "PoE Out + Data", which still
shows link up at 100 Mbps with no MAC learned → MR5U hung/brown-out, not a network problem. Thread died with it because the 11-28 fix pinned
Thread traffic to the MR5U. Other unavailable groups are older/unrelated (Sonos/UniFi Protect/iPhone since 11-28 HA restart + DNS timeouts).
No change made; needs an MR5U power-cycle (PoE re-seat or PoE cycle of Office port 1).

## 2026-11-29 — Investigation: "no ads with Proton VPN on"
Allowed (non-Apple) queries from the phone since 10:15 are dominated by Instagram/Facebook (`*.c10r.instagram.com`,
`*.c10r.facebook.com`), YouTube (`youtubei.googleapis.com`, googlevideo) and Amazon — all first-party ad
delivery, not DNS-blockable. Few unblocked third-party ad/click hosts: `bm-ads.io`, `*.tq-tungsten.com`,
`kmtrak.com`, `trakmatik.com`, `performtrx.com`. Proton VPN difference is likely NetShield + a foreign exit IP
(different/fewer ads), not Pi-hole failing. Asked user which app. No change.

## 2026-11-29 — Investigation: "still ads — is it Tailscale?"
No: since 07:00 every phone query reached Pi-hole from LAN `192.168.11.138`; zero from its tailnet IP
`100.102.49.41` (iphone183). After the HaGeZi reload (10:14) moloco/amazon-adsystem/adsmoloco are status 1
(gravity-blocked). Only stragglers: `bm-ads.io`, `aax-events-cell02-cf.eu-central.3px.axp.amazon-adsystem.com`
answered with status 17 (stale cache, pre-reload). FTL status codes: 1 gravity, 2 forwarded, 3 cache,
16 special domain, 17 stale cache. Remaining visible ads = app-cached creatives / first-party ads.

## 2026-11-29 — Added HaGeZi Multi PRO blocklist
`pihole.nix` `lists` += `https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/pro.txt`.
Copied only pihole.nix to the box (backup `~/nixos/pihole.nix.bak-pre-hagezi-20261129`), switched via
systemd-run (36 s). Switch didn't add the list → `systemctl start pihole-ftl-setup` (added list ID 2, gravity
rebuilt, exit 1 on the existing StevenBlack list as expected) + `reset-failed`. Verified: adlist 1 = 81,684,
adlist 2 = 238,865, gravity 320,549 unique; via `dig @127.0.0.1` amazon-adsystem aps, moloco, bidmachine,
app-ads-services, appsflyersdk → `0.0.0.0`; example.com resolves; pihole-ftl/HA/hermes/tailscaled active.

## 2026-11-29 — Investigation: ads persist with Pi-hole-only DNS on iPhone
Phone (`192.168.11.138`) now sends everything to Pi-hole: last 20 min 1451 queries, 403 blocked (28%).
Remaining ads are in-app ad networks NOT on StevenBlack, allowed by Pi-hole: `*.aps.amazon-adsystem.com`,
`*.dsp-api.moloco.com`/`adsmoloco.com`, `*.bidmachine.io`, `app-ads-services.com`,
`app-analytics-services.com`, `appsflyersdk.com`. Fix = a stronger blocklist (e.g. HaGeZi Pro) in
`pihole.nix`; offered to user, not deployed. `mask.icloud.com` is blocked (Private Relay off on this net).

## 2026-11-29 — DNS fallback: public ad-blocking resolver (AdGuard)
User wants a fallback for Pi-hole. A second Pi-hole on casaos was started (`services/pihole` compose,
host network, :53/:8053) and then **removed** at the user's request (container, dir and image deleted,
nothing committed in the compose repo; :53 free again). Decision: fallback = AdGuard DNS `94.140.14.14`
(blocks ads too, so iOS spreading queries across servers doesn't leak). README updated with the settings.

## 2026-11-29 — Investigation: "still seeing ads" on LAN iPhone
Phone Wi-Fi DNS was Manual: `192.168.11.21`, `192.168.11.1`, `2a02:8012:882b::1`. Verified Pi-hole fine
(pihole-ftl active, gravity rebuilt today 04:34, `dig @127.0.0.1 doubleclick.net` → `0.0.0.0`). FTL db last
24h: `192.168.11.138` 16.7k queries / 2.1k blocked, tailnet `100.102.49.41` 798/393. Cause: router + IPv6
router as extra DNS servers bypass Pi-hole. Advised: keep only `192.168.11.21`; Private Relay / in-app ads
(YouTube/Instagram) not DNS-blockable. No config change. Gotcha added to README.

## 2026-11-28 — tado app shows no devices: the Apple TV BR isn't forwarding (Tailscale still on it)
Test with the MR5U's Thread off: 0/6 tado reachable through the Apple TV. The MR5U carries HA's traffic; Apple Home uses the Apple TV's own radio. The tado app needs the Apple TV's NAT64
(the only one in the mesh) → broken. MR5U re-enabled, HA 6/6. The user must remove Tailscale from the Apple TV and restart it. Details: services/matter LOGBOOK + README.

## 2026-11-28 — tado/Thread outage: Tailscale on the Apple TV again
4/6 tado unavailable in HA, and the tado app showed no devices. Cause: Tailscale VPN active on the Apple TV, so the Apple TV BR loops traffic (known since 11-14).
Stopgap: homelab-notebook route pinned via the SLZB-MR5U + matter-server restart → 6/6 back in HA. The user must turn Tailscale off on the Apple TV, then delete
the temporary route. Details: services/matter + thread LOGBOOKs.

## 2026-11-27 — Zigbee: restored old coordinator IEEE on SLZB-MR5U (silent sensors + dead switches fixed)
6 air sensors had been silent for 2+ days, and the Kitchen switch / Entry Hall didn't respond. Cause: everything was still bound to the old coordinator IEEE. Wrote the NVM3
restored-EUI64 token on the MR5U so it answers as `0x8c8b48fffe9583ba`, and restarted z2m. The sensors are back and commands work. Entry Hall needs a breaker cycle.
The unplugged SLZB-06M is now an IEEE clone: erase it before reuse. Details: services/z2mqtt README ("Coordinator IEEE restore") + LOGBOOK.
## 2026-11-26 — Bike charger notification: no tap URL
Removed the tap-opens-device URL from the iOS push; buttons are reached by long-press (iOS limitation). See services/shelly.

## 2026-11-26 — Zigbee switches failing: stale old-coordinator binds; tapo + smlight fixes
Every Zigbee device still had binds to the pre-migration coordinator IEEE, which caused broadcast/unicast failures. A z2m external extension now removes
them (mains devices done; sleepy ones clean up on wake). Kitchen/Switch (one-way behind the Candeo router) and Entry Hall (orphaned) need a breaker
power-cycle. Also: tapo_control's pytapo bumped to 3.4.32 (deployed), HA's smlight entry for the retired SLZB-06M removed. Details: z2mqtt / homeassistant logbooks.

## 2026-11-26 — Bike charger arrival notification (iPhone)
Status sensor + actionable iOS push on arriving home, updated in place until dismissed. See services/shelly. Side findings:
tapo_control needs pytapo 3.4.32; smlight entry for the retired .228 still configured.

## 2026-11-26 — Bike charger: 10 W idle threshold, 700 W power limit, button moved to Hall card
Follow-up to the entry below, from the charger rating (42 V 3 A out, 2.5 A @ 240 V in). Details in services/shelly + homeassistant logbooks.

## 2026-11-26 — Bike charger Shelly plug: HA integration, dashboard button, idle cut-off
New Shelly Plus Plug UK (`192.168.11.252`, found via UniFi clients) powering the e-bike charger. On-device script
`bike-charger-idle-off` switches it off after 5 min at ≤5 W; nothing turns it back on. Added `shelly` to HA extraComponents
(deployed), added the config entry offline, added a Ground Floor dashboard button that opens the more-info dialog.
Verified: plug turned itself off at 12:40:37 after 5 min idle (0–0.7 W); HA recorded `switch.bike_charger` → off. Details: services/shelly.

## 2026-11-24 — Zigbee coordinator moved to SLZB-MR5U (no re-pairing)
z2m restored its backup onto MR5U radio 1. Same network, new coordinator IEEE `0xfc1119fffeaa036b`. Old SLZB-06M radio held in bootloader,
to be unplugged. homelab-notebook `home-automation.nix` synced from box to repo (box was ahead). Details: services/z2mqtt README +
LOGBOOK, hosts/homelab-notebook LOGBOOK.

## 2026-11-24 — Planned Zigbee coordinator move to SLZB-MR5U (no change yet)
Collected versions/device list from the z2m frontend; plan in chat. Device count in the z2m README corrected (26 → 19).

## 2026-11-24 — HA OTBR integration for the SLZB-MR5U
Added HA's OpenThread Border Router integration (`http://192.168.11.121:8080`) for visibility; HA Thread panel now lists both BRs on
`MyHome1662126353`. Thread dataset/role unchanged (verified via OTBR REST). See [services/thread](services/thread/README.md).

## 2026-11-24 — SLZB-MR5U enabled as 2nd Thread border router
New SMLIGHT SLZB-MR5U (`192.168.11.121`): radio 2 switched to built-in OTBR, joined the existing Apple Thread network
`MyHome1662126353` (dataset from HA's iOS-synced store) as router. It briefly self-formed a rogue `OpenThread-ESP` network, which was
disabled within seconds. Before/after ping + mesh diagnostics measured (no significant IP-level change yet; redundancy gained).
Radio 1 (Zigbee) untouched. New [services/thread](services/thread/README.md); matter README/TADO doc/lan-ipv6 note updated.

## 2026-11-18 — Pushed casaos compose repo to GitHub from a cloud session
User approved attaching `dgmneto/homelab` with push access. Cloned it here (GitHub `main` = `4c396c1` = casaos `origin/main`), bundled
casaos's `origin/main..main` (10 commits, `64886b3`…`06f846e`) over ssh, fast-forwarded, checked the diff for literal secrets (none;
OPENROUTER key / terminus passwords come from env/gitignored `.env`), pushed: `4c396c1..06f846e`. On casaos, `update-ref
refs/remotes/origin/main 06f846e` → `git status` = `main...origin/main` (in sync). The recipe is now in the casaos README, and CLAUDE.md
points to it; MIGRATION.md's "local only" note for `511e3d6` is corrected.

## 2026-11-16 — Rack case: both west posts float, shorter; Ethernet jack opening
`hardware/case/build_case.py`:
- **Floating posts.** The NW lid post now floats like the SW one. Both come from `floating_post()`: a 7 x 7 column hung off the west wall and the south wall / front panel, with a 45 deg wedge underside.
- **Shorter.** The posts are now `FLOAT_POST_H` = 10 mm (wedge 7 + 3 straight), down from ~14.5, so the tip sits at Z 31.7. Asserts keep them 1 mm clear of the fan top and of the board's tallest part, and tall enough for the wedge.
- **Ethernet jack opening.** At the user's request, the front panel now has a through opening around the board's drop-jaw jack instead of being closed. The former inner `rj45_jack_pocket` now runs through the panel: X 19.2-36.4, Z ~20.7 to frame top + 0.3. There is still no hood, so nothing holds a plug down on the springs.

Rebuilt: tray.stl and tray_rig.stl are manifold. Checked in renders: the front shows the jack through the new opening, and both west corner posts are short wedges. Not printed yet.

## 2026-11-16 — Rack case: tray_rig.stl, whole-tray skeleton test print
The user wanted one quick test print that covers everything, not just the fan. `build_tray_rig` in `hardware/case/build_case.py` intersects the real tray, at full height, with keep volumes. It keeps:
- all 7 board standoffs + pins
- both fan posts + pins
- the 4 drive screw holes (floor discs with counterbores)
- the front panel strip from the west wall to past the power button (ports, RJ45 jack pocket, button hole), cut off 3 mm above the highest opening
- the SW corner: west wall with the fan exhaust grill, a bit of south wall, and the floating post.

The pieces are tied together by strips of the tray's own floor: a minimum spanning tree over the anchors, plus each node's next-nearest link. The strips are part of the same intersect, so there are no coplanar unions. A first try with a separately unioned bar frame gave 26 non-manifold edges.

Result `out/tray_rig.stl`: ~60 cm³ against ~240 cm³ for the full tray, footprint ~180 x 238 mm. Board, fan and drive all mount at their real positions. Manifold. Checked in renders with and without the board/fan models. Not printed yet. `fan_rig.stl` stays as the smaller fan-only check.

## 2026-11-16 — Rack case: fan on pins + fan_rig.stl test print
`hardware/case/build_case.py`: the fan's two posts now end in chamfered pins (`FAN_PIN_D` 2.55 mm, 4 mm tall) through its 2.7 mm holes instead of M2.5 pilot holes, so no screws; the fan drops on like the board. The diameter copies the board's 0.16 mm undersize (PIN_D 3.40 in 3.56 holes). New quick test print `out/fan_rig.stl` (`build_fan_rig`, ~77 x 90 mm footprint, 13.5 mm tall, 164 kB). It has the two fan posts + pins and the board's H4/H7 standoffs + pins (the holes the fan was triangulated against) on a 2 mm bar frame, everything lowered by the same amount (fan posts 3 mm). The board drops on H4/H7 and the fan on its pins. That checks the fan pin fit, the fan's position against the board, and the fan top being flush with the board top. Verified in a render with the board and fan models in place; tray and rig export manifold. Not printed yet.

## 2026-11-16 — Rack case: tray fixes after the first full print
Feedback from the user's first tray print, applied in `hardware/case/build_case.py`:
- **SSD bosses removed.** The drive now sits flat on the floor (Z 2.5-12.0), with counterbored M3 holes straight through the 2.5 mm floor (`DRIVE_BOSS_*` gone). That leaves ~1 mm of floor under each screw head, so use thin-head drive screws.
- **SW lid post floats above the fan.** The full-height SW corner post collided with the blower. It is now `sw_post()`: a 7 x 7 column hung off the west and south walls from 1 mm above the fan top (`SW_POST_CLEAR`, Z 27.1) up to the lid, with a 45 deg wedge underside rising east from the west wall, so it prints without support. An assert guards room for it. The lid-screw pilot breaks through the wedge underside, which is harmless.
- **RJ45 hood removed.** The hood, its channel/latch cuts, `rj45_test.stl`, `rj45_fit_*.stl` and their renders are deleted, along with the `RJ45_*` hood constants. The front panel is now closed over the jack. Only the inner pocket for the board's jack housing remains, leaving ~0.7 mm of panel skin in front of it.
Rebuilt: tray.stl is manifold; fit_test.stl keeps its 4 pre-existing non-manifold edges. Checked in a SW-corner render and a front render: the post clears the fan, and the panel shows only power/HDMI/USB openings. Not reprinted yet.

## 2026-11-16 — Merged six stranded claude/* branches into main; committed casaos live config
Previous cloud sessions had pushed work to branches that were never merged. Merged into `main` (`--no-ff`):
`claude/relaxed-dirac-8odk24` (also contains `claude/ecstatic-meitner-51euhx`), `vigilant-newton-jh54lu`,
`happy-ride-g47q8i`, `bold-johnson-7nbz0z`, `keen-euler-s04txq`, `jolly-keller-0ju1da`, and later the same day
`fervent-shannon-d8ej9s` (casaos rack case). Conflicts were resolved one at a time. Logbooks: each branch's entries
describe different work, so all were kept, ordered newest-first by the time of the commit that added them (a first pass had put
same-day entries out of order; fixed in a follow-up commit, which also fixes 2026-11-11 entries that were oldest-first on their own branch).
`services/matter/README.md`: the two "all tado unavailable" runbooks were combined into one runbook with cause #1 (UniFi RA, 11-11) and
cause #2 (Tailscale on the Apple TV causing a routing loop, 11-14). `hosts/casaos/README.md`: the two hardware descriptions were combined into one section
(ZimaBoard 832 identity + measured CPU/RAM/load + case link).
casaos `/home/dgmneto/homelab`: the uncommitted prowlarr (internalNetwork), watchtower (Sun 10:00 schedule) and untracked
`services/hermes/` compose files matched the running containers (`docker inspect`), so they were committed as dgmneto. The repo is now
**10 commits ahead of origin, so push from the Mac** (this session could not get push access to `dgmneto/homelab`). Also: this session's
Tailscale had logged out, so `ssh casaos` failed until the hook was re-run (noted in services/tailscale README).

## 2026-11-16 — casaos rack case designed
A 10" 3U printable case for casaos (ZimaBoard 832, SAS HBA via a riser, Flex-ATX PSU, 2 SATA + 2 SAS 3.5" drives) in `hosts/casaos/hardware/case/`. Detail in the casaos host logbook.

## 2026-11-15 — Rack case: rear support brackets
Left/right L brackets for the Lab Rax rack's rear posts; the case rests on their ledges. Detail in the homelab-notebook host logbook.

## 2026-11-15 — Rack case fit check against the Lab Rax 5U rack
Checked the case against the printable Lab Rax 10" 5U rack STLs: it fits between the posts (222 vs 220 mm) and reaches about to the rear posts. Rear support must be a separate bracket, not case ears. Detail in the homelab-notebook host logbook.

## 2026-11-15 — Rack case: child board mounts removed
The child board now lies loose in the case: posts, rear openings and fit_childboard.stl removed. Detail in the homelab-notebook host logbook.

## 2026-11-15 — Rack case: power button hole
12.3 mm hole in the front panel for a 12 mm momentary button wired to the keyboard FFC's power pins. Detail in the homelab-notebook host logbook.

## 2026-11-15 — Rack case: rear Ethernet cable hole for a USB adapter
16 x 14 mm hole in the rear wall for an Ethernet cable to a USB Ethernet adapter inside. Detail in the homelab-notebook host logbook.

## 2026-11-15 — homelab-notebook link check: 1 Gbps→100 Mbps downshift ("check cabling!"), link flaps, reboots
Detail in the homelab-notebook host logbook.

## 2026-11-15 — homelab-notebook flapping: hard reboots, back for ~1 min, down again
It came back around 21:42 after an abrupt crash at 21:29, with all home-automation services active, then dropped off the LAN again within a minute. It looks like repeated power loss or crashes. Detail in the homelab-notebook host logbook.

## 2026-11-15 — homelab-notebook unreachable (investigation)
homelab-notebook is down: Tailscale shows it offline (last seen ~4h ago), and on the LAN casaos gets no ARP reply for 192.168.11.21. Home automation (HA, z2m, mosquitto, matter) is down with it. Detail in the homelab-notebook host logbook.

## 2026-11-15 — Investigation: can any host run a Satisfactory dedicated server?
Read-only. `ssh casaos` → `lscpu`/`free`/`dmidecode`/`docker stats`: Celeron N3450 4c, 7.6 GiB (max 8 GB), load ~5, swap in use.
homelab-notebook per README: Celeron N4020 2c, 11.7 GB (HA stack uses ~2 GB), 5400 rpm HDD. Verdict: neither is adequate
(game server wants ~12–16 GB RAM + strong single-thread CPU); casaos hardware added to its README.

## 2026-11-15 — Matter outage root cause: Tailscale on the Apple TV
User had enabled Tailscale on the Apple TV (Thread BR) ~2026-11-14 19:00. After they turned it off (tailnet shows `apple-tv` offline), `ping -6` to node addresses works and nodes 2,3,7,8,9,10 all logged `Subscription succeeded` by 12:51. Documented as the first thing to check (matter + tailscale READMEs).

## 2026-11-15 — TRMNL "broken" + many HA entities unavailable (investigation)
HA: tado° X Matter entities all unavailable since 2026-11-14 19:04: Apple TV (Thread BR) ↔ UniFi IPv6 routing loop
(`tracepath -6` to node addresses); fix = restart Apple TV. Runbooks added to matter + homeassistant READMEs,
`services/homeassistant/tools/unavailable.sql`. TRMNL: server pipeline verified healthy end to end (see terminus
LOGBOOK); device-side issue pending the user's description. No changes on servers.

## 2026-11-15 — Health check: both hosts up (investigation, no changes)
From a cloud session over Tailscale (`ssh claude@casaos`, `ssh claude@homelab-notebook`).
- **casaos**: up 60 days, load ~2. Disks fine: `/` 54%, `/footage` 7%, `/library` 60%; both LVM RAID1 LVs
  `Cpy%Sync 100`; no disk I/O errors in dmesg. All long-running containers Up (plex, jellyfin, sonarr, radarr,
  bazarr, prowlarr, qbittorrent, gluetunProtonVPN, overseerr, arani, nginxIntern, nginxProxyManagerProd, ddns,
  watchtower, autoheal, terminus stack, trmnl-ai). Exited: `hermes` + `hermes-docker-proxy` (5 weeks — old
  casaos copy, hermes now runs natively on homelab-notebook) and the one-shot `terminus-init-certificates-1`.
- **homelab-notebook**: no failed units; home-assistant (HTTP 200 on :8123), zigbee2mqtt, mosquitto,
  matter-server, pihole-ftl, hermes-agent/hermes-backend, tailscaled all active; `/` 4%;
  `homelab-backup.timer` last ran 03:42 today. Gotcha: `uptime` reports "2875 days" — bogus (clock/uptime
  quirk), ignore it. The unit is `hermes-agent`, not `hermes` (`systemctl is-active hermes` says inactive).

## 2026-11-11 — Killed plex-qbittorrent-watchdog
User asked to kill it ("isn't working properly"). It had been stuck since 10:50 thinking Plex was
streaming, holding 7 torrents stopped. Stopped + disabled the `dgmneto` user unit on casaos, resumed
the torrents it held (4 resumed, 3 already gone), and marked it decommissioned across
services/plex, qbittorrent, watchdog, casaos cron.md, notes. Detail in
`services/plex-qbittorrent-watchdog/LOGBOOK.md`.

## 2026-11-11 — What the new UniFi "Matter" tab is
Investigation only. It came with Network 11.0.99 (overnight auto-update): Thread/Matter monitoring that pairs into devices as an
extra fabric; not a controller or BR. Not configured (no settings keys, v2 matter/thread endpoints 404). Recommended leaving it off
(fabric slots). Documented in services/unifi/README.md.

## 2026-11-11 — Node 8: online on Thread, SRP registration missing
User: Small Room TRV responds in Apple Home (setpoint change triggered heating). Direct DNS-SD lookup of
`BFABFD88F60E01A6-0000000000000008._matter._tcp` from homelab-notebook → no answer (node 2 resolves fine). So the device is on
the mesh but has no SRP/DNS-SD registration at the Apple TV; Apple Home/tado don't need it, matter-server does. Advised a
battery reseat. Read-only.

## 2026-11-11 — Small Room TRV (node 8): not advertised on any fabric
User: it shows in tado and Apple Home. mDNS browse (tools/browse.py) at ~13:10: 21 `_matter._tcp` records, grouped by Thread
host = 5 devices, each on HA fabric `BFABFD88…` plus 2–3 other fabrics (Apple/tado). Node 8 has no record on **any** fabric,
so it is not registered with the Apple TV BR at all; Apple Home/tado likely show a cached tile. Asked the user to test it
(change setpoint → reacts / "No Response"), then reseat batteries to force a Thread rejoin. Read-only.

## 2026-11-11 — UDR restart fixed the RA; 5/6 tado nodes back
User restarted the UDR ~12:51 UTC. Polled `tools/ra.py` from homelab-notebook: offline 12:52–12:53, at 12:53:54 RA from
`fe80::7a45:58ff:feb1:a57d` again; v6 default route back, `curl -6 ipv6.google.com` 200. Nodes 3/7/9/10 resubscribed by
12:53:52 on their own. Node 2 had hit matter-server's "giving up after 30 minutes" (11:17) and never retried →
`sudo systemctl restart matter-server` on homelab-notebook at 12:59; node 2 back 13:00. **Node 8 (Small Room TRV) still
down**: no `_matter._tcp` record on mDNS since the morning, so matter-server never tries it; device/Thread side, needs a
check in the tado app. Runbook gotchas added to services/matter/README.md.

## 2026-11-11 — tado outage: trigger = overnight UDR auto-update (UniFi API)
Read-only, via `UNIFI_API_KEY` + the Site Manager connector. UniFi system log: UDR firmware 5.1.35 → 6.0.17 at 04:02:59 UTC
and UniFi Network 10.6.109 → 11.0.99 at 04:17:23 UTC (auto-update daily 03:00). Default IPv6 settings unchanged (PD, SLAAC,
RA on). Re-checked 12:45: `tools/ra.py` still shows the RA from `2a02:8012:882b::1`; `tools/nodes.py` all 6 nodes
`avail=False`; homelab-notebook still has no v6 default route. Nothing changed on the gateway; restart proposed to the user.

## 2026-11-11 — UniFi controller checked via API (closes tado X audit UniFi items)
Read-only. `UNIFI_API_KEY` is a Site Manager key: `api.ui.com/v1/{hosts,sites,devices}` → 200; local `https://192.168.11.1`
→ 403 from the agent proxy (private IP). Full Network-app reads work through the cloud connector
`api.ui.com/v1/connector/consoles/<id>/proxy/network/...`; wrapped in `services/unifi/tools/unifi.sh` (redacts secrets —
`rest/setting` returns the device SSH password in clear; raw dumps deleted). Findings: Apple TV `.236` (Tv unit Flex Mini
port 5) and homelab-notebook `.21` (Office U6 IW port 4) wired on **Default**; both SSIDs on Default, no client
isolation, IGMP snooping off, mDNS reflector on; Default IPv6 = PD + SLAAC; firewall = 82 predefined zone policies only,
External→Internal blocked v4+v6. **Root cause of the ~94 Mbps Apple TV ceiling: Tv unit uplink (Main Switch port 1)
negotiates at 100 Mbps** (0 errors) — likely a 2-pair cable. TADO-X-READINESS UniFi row now PASS; new services/unifi
README; lan-ipv6 note, Plex runbook, CLAUDE.md updated. Nothing changed on the network.

## 2026-11-11 — tado devices all unavailable: Thread path down
matter-server/HA fine; the Thread devices can't be reached through the Apple TV from any LAN host since 06:27. The UniFi now
sends IPv6 RAs from a non-link-local address (hosts lose their v6 default route). Waiting on user checks. Detail in services/matter.

## 2026-11-10 — Tapo camera working in HA again
tapo_control stays in HACS. Nix now supplies onvif + pytapo 3.4.30 + python-kasa; deployed and verified (camera entities live).

## 2026-11-10 — Hall light diagnosis, TRV rejoin blocked, octopus_energy to HACS
Entry hall switch lost its Zigbee route (mesh down to 2 routers after the thermostat swap): power-cycle needed. 3 old TRVs
rejoined → removed + blocklisted (Nix too). octopus_energy moved from Nix to HACS (+pydantic), deployed. Detail in the
host/service logbooks.

## 2026-11-10 — Apple Home duplicates of tado removed
HA HomeKit Bridge no longer exports `climate`; tado devices stay native in Apple Home. Detail in the homeassistant logbook.

## 2026-11-10 — Retired the Zigbee heating; tado° X on the dashboard
Removed 6 old heating devices from z2m (MQTT remove request), and from HA 8 heating automations, `zoned_heating` and a template
helper (HA stopped; backups taken). The Home dashboard now uses the tado climate entities. Verified post-restart. Detail in the
homeassistant/z2mqtt logbooks.

## 2026-11-10 — Found the Zigbee heating devices the tado° X replace
4 AVATTO TRVs (still online), Shelly hall relay and Bosch dining-room thermostat (both offline since 11-09), plus 8 HA
automations still bound to them. Read-only; detail in services/matter README.

## 2026-11-10 — tado° X devices via Matter: HA entity check
6 tado° X devices (2 thermostats, 4 TRVs) commissioned to HA on 11-09, all online. Loft TRV still on fw 1.0 and briefly
flapped; one stale humidity entity; messy entity IDs. Detail in services/matter LOGBOOK/README.

## 2026-11-09 — HA: Ground Floor thermostat dashboard icon fixed
Matter thermostat has no `hvac_action`; bubble-card icon script now derives it and has a static fallback. Detail in
`services/homeassistant/LOGBOOK.md`.

## 2026-11-07 — Rack case: RJ45 height-variant fit pieces
Six `rj45_fit_<dz>.stl` (hood height -0.5..+0.5 mm), each located on the H1/H2 board pins. Detail in the homelab-notebook host logbook.

## 2026-11-07 — Rack case RJ45 hood uses the proven cover's dimensions
Hood channel 12.5 W x 7.15 H, latch slot 7.2, copied from a third-party cover that fit perfectly. Outputs regenerated. Detail in the homelab-notebook host logbook.

## 2026-11-06 — tado° X audit: firewall plan finalised (second review)
Read-only. `matter-server --help` (8.1.2): no option to pin the CHIP UDP port (`--port` = TCP websocket). Unit:
DynamicUser, empty CapabilityBoundingSet; `ip_unprivileged_port_start` 1024. Gotcha found: MainPID is the start
wrapper, the socket owner is its child, so match `sudo ss -uapn` against the unit's cgroup PIDs. Plan now: a Stage-1
LOG rule plus a passive /proc/net/nf_conntrack snapshot, with 4 correlation criteria (DPT, DST, tuple-expiry timing,
symptom). Stage 2 accepts `-i enp2s0 -s fde9:b6c5:757::/64 -p udp --dport 1024:65535`, with no dependence on
ip_local_port_range. Added `services/matter/tools/matter-fw-check.sh` (drift check); ran it read-only on the box:
exit 0 on the real state, 3 WARNs on planted mismatches. Nothing deployed.

## 2026-11-06 — tado° X audit: firewall recommendation narrowed after review
User pushed back on the `fc00::/7` accept rule as too broad. Read-only checks on homelab-notebook: refused packets aren't
logged (no LOG in `nixos-fw-log-refuse`), `/proc/net/nf_conntrack` readable, ephemeral ports 32768–60999, rpfilter on.
New recommendation: stage a log-only rule, then (only if drops seen) accept `-i enp2s0 -s fde9:b6c5:757::/64 -p udp
--dport 32768:60999`; conntrack timeout bump only as complement; prefix-drift check documented. Nothing deployed.

## 2026-11-06 — Audit: network readiness for tado° X (Matter-over-Thread via Apple TV)
Read-only. Via `ssh claude@homelab-notebook` / `claude@casaos`: `ip addr/route/neigh`, NM, ip6tables, `ss`, journals,
HA `.storage` (config entries + device registry, no datasets/secrets), passive mDNS browse with HA's python-zeroconf and
one Router Solicitation (`services/matter/tools/{browse,ra}.py`). Findings: sole Thread BR = Apple TV 4K gen 3
(`AppleTV14,1`, tvOS 27.2) `192.168.11.236`, active leader/BBR, RIO `fde9:b6c5:757::/64` routed on homelab-notebook;
HA matter/thread entries healthy, 0 Matter nodes, no HA Thread dataset; UniFi no longer advertises ULA `fd00::/64`
(notes/lan-ipv6.md corrected); no HA/matter containers on casaos. No blockers; suspected: ephemeral CHIP UDP port not
in NixOS firewall, single BR, stale fd00 sockets. NAT64, coverage, commissioning UNVERIFIED until a device exists.
Report: services/matter/TADO-X-READINESS.md.

## 2026-11-04 — Confirmed: hvc1 remux of Spider-Man plays on the Apple TV
User report. Root cause (hev1 tag) confirmed. Widow's Bay S01 still hev1 (not fixed yet).

## 2026-11-04 — Spider-Man remuxed to hvc1, kept side by side with the original
At the user's request: lossless `-c copy -tag:v:0 hvc1` remux in the jellyfin container (21:06–21:25, EXIT=0). Verified
vs the original: tag hvc1, nb_frames 208511 both, duration 8700.672 s both, size −4.5 KB, DV record dropped (HDR10), +1
chapter data stream. Saved as `… [WEBDL-2160p][HDR10 hvc1][EAC3 Atmos 5.1][h265]-BTM.mp4` (qbittorrent:arrstack 664)
+ a copied pt-BR.srt, next to the original; Plex folder refresh → ratingKey 4219 has 2 versions (media 4960 original,
5070 hvc1). Not yet confirmed on the Apple TV. Widow's Bay (also hev1) untouched.

## 2026-11-04 — Spider-Man buffering, take 2: `hev1` codec tag, not the network
The user pushed back on "network-bound" (94 Mbps link vs a 30 Mbps file). Re-checked: the player read ahead faster than real
time and **never** reported anything but `state=buffering time=0` (126 timelines, 20:42–21:05, several restarts), so it
never started at all. File is well-interleaved (ffprobe). Root cause: the video track is tagged `hev1` (ffmpeg remux by the
BTM release group), which Apple's AVFoundation won't play in MP4. All 11 `hev1` files in the library are BTM: Spider-Man +
Widow's Bay S01 (0 views since 07-18). Fix proposed: lossless remux `-c copy -tag:v hvc1` (1.8 TB free), or grab
another release. Not applied yet (needs the user's OK). The runbook in services/plex was corrected.

## 2026-11-04 — Spider-Man buffering on the Apple TV: network-bound direct play, not transcoding (SUPERSEDED, see above)
Investigation (read-only). Plex logged **direct play** (no transcode) for `Spider-Man: Brand New Day` (ratingKey 4219,
4K DV p8.1 HEVC, 29.8 Mbps MP4) on the Apple TV `192.168.11.236`. From the Plex log: 11.4 GB transferred in 16.6 min
(≈92 Mbps, link saturated, a ~94 Mbps ceiling on every long read), but only 5.84 GB unique (49 % re-downloaded). The Apple TV
link looks like 100 Mbps-class (casaos NIC is 1 Gbps; notebook → Plex over the same routed path = 150–190 Mbps).
Orion's hypothesis (DV forcing a transcode) was wrong. Orion was also running software `ffmpeg` decode tests in the jellyfin
container, which pinned the N3450 CPU at 0 % idle during playback. I didn't kill it (blocked; left to the user). Runbook in
services/plex/README.md; Orion's `orion-house` skill got the lessons.

## 2026-11-04 — Hermes (Orion) can reach Plex for playback debugging
Orion told the user it had no Plex access: it had guessed `plex.intern.dgmneto.com:32400`, which doesn't exist. Root
causes: (1) the Plex URL wasn't written down anywhere Orion reads; (2) `profiles/orion/skills/media` was still a
symlink to Docker-era `/opt/data/skills/media` (dead since 10-08), so Orion had lost its house skills. Fixed both
(details in services/hermes). Plex needs no token from the LAN (`allowedNetworks=192.168.0.0/16`). Verified as
user hermes: status/transcode sessions, history, sections → 200; Plex logs readable via `ssh casaos docker exec`.

## 2026-11-02 — trmnl-ai: unclosed code fence + weather-outage resilience
Fixed literal "```html" on the screen and the "No forecast" layout caused by Open-Meteo 503s (cache
last good source data up to 6 h). Fresh render verified. Details in services/trmnl-ai.

## 2026-11-02 — TRMNL frozen since Fri 15:11 → terminus worker fixed
AI Board (Terminus ext 2) had never been rebuilt by the scheduler: worker hadn't picked up the
schedule and wasn't on internalNetwork, so it couldn't reach `trmnl-ai`. Restarted worker, added it
to internalNetwork (172.21.0.142). Verified auto-rebuild at 14:10. Details in services/terminus.

## 2026-11-01 — Native IPv6 on the LAN (Zen /48 via UniFi prefix delegation)
User enabled WAN DHCPv6 (PD /48) and set the Default network to Prefix Delegation + SLAAC in UniFi. First check (15:3x) the RA
still carried only fd00::/64; after the LAN network change was saved, RA = `2a02:8012:882b::/64` + `fd00::/64`. Verified 17:23:
casaos and homelab-notebook have 2a02:8012:882b:0:… addresses, curl -6 ipv6.google.com 200, ping6 ~6 ms, Octopus API reachable
over v6; Thread route `fde9:b6c5:757::/64` intact; HA/matter/z2m/mosquitto healthy. Inbound-from-internet blocking not verified
(cloud agent lacks IPv6). `notes/lan-ipv6.md` rewritten.

## 2026-11-01 — Deleted casaos backup.sh + its root cron (user request)
Root crontab saved to `/root/crontab.bak-20261101`, then removed the only line (`0 5 * * 0 … ./services/backup.sh`); diff confirms
one line. `git rm services/backup.sh` in the server repo (29f0fef, local). Root's crontab is now empty; other jobs (cron.d,
dgmneto/openclaw crontabs) untouched. Server repo now 7 commits ahead of origin + uncommitted prowlarr/watchtower edits + untracked
hermes/; needs a push from the Mac. (cron.md already said "BROKEN" since 2026-08-08; I should have read it before re-diagnosing.)

## 2026-11-01 — casaos repo backup (Sunday backup.sh) broken since 2025-04; prowlarr docs corrected
Investigation. Cron ran `backup.sh` 2026-11-01 05:00:01 and exited in 1 s with output discarded. Root cause: (1) root vs dgmneto-owned
repo → git "dubious ownership" (reproduced); (2) GitHub rejects both casaos keys (`ssh -T` → publickey denied). Last auto-backup
commit 2025-04-03. Unpushed: 6 commits (trmnl-ai ×4, mosquitto extra_hosts, deprecated/ move) + uncommitted live edits (prowlarr off
the VPN onto internalNetwork since 2026-06-22; watchtower cron schedule) + untracked services/hermes/; checked, no secrets. Also found
the docs claiming prowlarr is in gluetun's namespace were stale (running container: internalNetwork; NPM host 6 → prowlarr:9696,
302 OK): fixed CLAUDE.md, hosts/casaos/README.md, gluetun README. Proposed fix (needs user: a GitHub deploy key): run backup as
dgmneto with a dedicated write deploy key, set -e + log file, commit only when dirty.

## 2026-11-01 — Post-sweep fixes: HACS/repairs/automation cleanup, casaos stacks to deprecated/, IPv6 diagnosis
HA stopped 15:16:13–15:16:38 (backups `*.bak-pre-fixes-20261101`): removed `better_thermostat` from hacs.repositories/hacs.data
+ its 2 HACS entities; deleted the dead `http:` YAML block; repointed the off automation to the dining-room thermostat (left
off, as the (NEW) calibrator covers it); cleared Repairs. Verified: 0 open repairs, automation off, proxy 200. casaos server
repo: `git mv services/{homeassistant,z2mqtt,mosquitto,matter} deprecated/` + README (c1633a0). IPv6: LAN is ULA-only (router
advertises fd00::/64 + default route, no upstream) → new note `notes/lan-ipv6.md`. tapo_control left open (user decision).

## 2026-11-01 — HA: removed dead entities (user request)
With HA stopped (15:11:35–15:11:49) and backups `*.bak-pre-dead-cleanup-20261101`: deleted the webOS TV integration (entry
01JQQ6J8…, device + 2 entities), 13 dead mobile_app sensors (iPhone: activity/steps/distance/floors/pace/cadence/pressure/focus;
iPhone 13 Pro (2): kiosk brightness/volume, camera stream), and disabled (`disabled_by: user`) the UniFi Front Garden camera's
vehicle event + privacy switch (live integration, would be recreated). Entities 964→949, devices 61→60, entries 38→37. Verified
after boot: nothing re-created, no new errors. HACS restart_required repairs persisted through the restart (they need dismissing).

## 2026-10-31 — Post-migration sweep (HA stack on homelab-notebook + casaos leftovers)
Investigation only. Clean: no failed units; z2m 26/26 interviewed, 0 warnings; mosquitto/matter no warnings; unavailable entities =
pre-move baseline; only custom card type (bubble-card) now served; template sensors live; nightly backup ran 03:40; NPMs have no
hosts pointing at removed containers; casaos disks 6%/42%. Found: `better_thermostat` + `tapo_control` HACS code missing
(the former unused); a dead, already-off automation targeting the deleted ground-floor thermostat; stale HACS "restart required"
repairs + `http yaml_still_present_after_migration`; Octopus API timeouts every few hours (upstream, cached fallback); met.no DNS
errors only for 3 min after boot; laptop IPv6 egress fails fast (ULA only, no impact). casaos: compose files for the 4 removed
services still exist (only a manual `up` would revive them); server repo is 5 commits ahead, `backup.sh` pushes Sundays and its
`git add .` would add untracked `services/hermes/` (compose only, no secrets).

## 2026-10-31 — HA dashboard "Configuration error" on every card: Bubble-Card JS missing, restored
User's phone showed every card as "Configuration error" after the move. Cause: all 13 cards are `custom:bubble-card`, and
`/hacsfiles/Bubble-Card/bubble-card.js` returned 404. The folder was absent on casaos too (HACS still listed v3.1.6 as installed;
`www/community` last touched 2026-09-22), so phones had been running on cached JS. Fetched v3.1.6 `dist/bubble-card.js` from the
GitHub tag (no release asset) into `/var/lib/hass/www/community/Bubble-Card/` (+.gz, owner hass). Now 200 locally and via
ha.intern. No HA restart needed. Diagnostic recipe added to the homeassistant README.

## 2026-10-31 — HA migration Phase 4: Home Assistant moved to homelab-notebook (stack complete)
Pre-staged static files, then `docker stop` HA 10:22:20 → copied DB + .storage → cutover script (internal_url,
configured_adapters eth1→enp2s0) → deploy → HA up 10:24:54; nginxIntern host 18 → 192.168.11.21:8123. Proxy got 400 until I
found HA keeps `trusted_proxies` in `.storage/http` (YAML ignored) and added 192.168.11.13/32 (NAT source of nginxIntern):
200 at 10:26:33 (~4 min user-facing downtime). Added samsungtv/homekit_controller/pytapo, then a clean boot. Unavailable-per-platform
identical to pre-move; mqtt 0 unavailable; MQTT + Matter connected. casaos HA container removed; no HA-stack containers left there.
Backup (148M over LAN in 3.7 s) OK. Open: HACS redownload of tapo_control; archive old casaos dirs after ~1 week.

## 2026-10-30 — HA migration Phase 3: matter-server moved to homelab-notebook
No Matter devices were commissioned (0 nodes; HA 0 matter devices). TBR reachable (1 ms) from the laptop. casaos container
removed (pre-move copy kept), data → `/var/lib/private/matter-server`. First start crashed on a vendor-ID mismatch
(module 4939 vs the fabric's 0xFFF1). Fixed with `vendorid = 65521`, re-copied the data (the crash had rewritten chip.json),
then a clean start. HA's matter URL → `ws://192.168.11.21:5580/ws` via `.storage` edit with HA stopped (~1 min down).
Verified HA connected to the laptop :5580 and :1883. Backup now includes matter. Details: `services/homeassistant/MIGRATION.md`.

## 2026-10-30 — HA migration Phase 2: zigbee2mqtt moved to homelab-notebook; casaos mosquitto removed
casaos mosquitto `compose down` (0 clients since Phase 1; data kept). z2m: casaos container down 21:53:30, data staged
into `/var/lib/zigbee2mqtt` with `z2m-split.js` (SETTINGS MATCH), deployed. First start refused (pan_id/ext_pan_id
can't be `!secret`), so I made them Nix literals and redeployed: "Adapter network matches config", resumed, 26 devices, MQTT
connected ~21:56. Verified: health_check healthy, 265 discovery configs, frontend 200. nginxIntern host 21 repointed
to 192.168.11.21:8080 (200 via proxy). Backup now includes zigbee2mqtt. Details: `services/homeassistant/MIGRATION.md`.

## 2026-10-30 — HA migration Phase 1: mosquitto moved to homelab-notebook
Laptop: hashes → `/etc/mosquitto-secrets/`, `mosquitto.enable = true` deployed, seeded with casaos' `mosquitto.db`
(265 retained discovery configs on both). casaos: `extra_hosts: mosquitto:192.168.11.21` in z2mqtt + homeassistant
compose, recreated with `docker compose -f … up -d` (server repo commit 511e3d6). Verified via the new broker: z2m online +
health_check healthy, device traffic flowing, old broker 0 clients, no HA MQTT errors. Downtime: z2m ~30 s, HA ~3m45s
(LSIO image permission pass on recreate). Details: `services/homeassistant/MIGRATION.md`.

## 2026-10-30 — HA migration: nightly laptop→casaos backup live; Phase 0 complete
User approved creating the access. casaos: `nbbackup` user, write-only rrsync key from 192.168.11.21, prune cron.
Laptop: deployed `home-automation.nix` (services still off) with the `homelab-backup` timer; verified the
restriction (read/escape/shell refused) and a successful service run. Details: `services/homeassistant/MIGRATION.md`
§ Backups; host logbooks for both machines.

## 2026-10-30 — HA migration: backup to casaos designed, access step pending
User reserved 192.168.11.21 on the router and chose casaos `/footage` as the backup target, over the plain LAN
(no Tailscale). Added the `homelab-backup` service+timer and pinned casaos' ed25519 host key (verified the same
over the LAN and on the box: SHA256:Pi5MQV0M…) in `home-automation.nix`; the all-off config builds
(EXIT=0). Creating the `nbbackup` user + forced-command key on casaos was **blocked by the permission
classifier** (new cross-host access), so nothing was created on either host. Pending user approval; steps in
`services/homeassistant/MIGRATION.md` open item 2. casaos has `/usr/bin/rrsync` (rsync 3.2.7), `/footage` 437G free.

## 2026-10-30 — HA stack → homelab-notebook: Phase 0 (groundwork, nothing switched)
Planned moving mosquitto/z2mqtt/matter-server/homeassistant from casaos Docker to homelab-notebook
NixOS in 5 phases; runbook + findings in `services/homeassistant/MIGRATION.md`. Verified from the laptop:
TCP to the coordinator 192.168.11.228:6638 and all casaos endpoints; IPv6 + an apparent Thread border-router
route (`fde9:b6c5:757::/64`). Versions: HA 2026.10.4 needs nixpkgs-unstable (26.05 has 2026.5.4); z2m 2.14.2,
mosquitto 2.1.2, matter 8.1.2 match exactly. Added `nixos/home-automation.nix` (per-phase toggles, all off),
`nixpkgs-unstable` flake input and a build-only `homelab-notebook-ha-preview` output; built it in
`~claude/ha-preview` (EXIT=0, all from cache). **Not deployed**: the box's `~/nixos` is unchanged. Copied the
newest HA backup off-host to `homelab-notebook:/var/backups/ha-migration/`. Found `octopus_energy` code also
missing on casaos (like tapo_control); fixed the matter container name in docs (`matter-server`). Open:
DHCP reservation and a backup destination (need the user).

## 2026-10-30 — AI Board: no tiny glyphs
Second piece of design feedback (weather icons unreadable) applied to `prompt.md`, render verified.

## 2026-10-30 — AI Board now on DeepSeek V4.1 Flash, bolder prompt
User's model pick + first design feedback applied and verified by viewing the render. Detail in
`services/trmnl-ai/LOGBOOK.md`.

## 2026-10-30 — trmnl-ai bake-off round 2 (open-weight, reasoning off)
11 cheap models; DeepSeek V4 Flash ($0.0006/screen) is the cheapest that renders cleanly; Haiku 5.5
with reasoning off is $0.0014. All renders sent to the user to pick. Detail in `services/trmnl-ai/`.

## 2026-10-30 — trmnl-ai model bake-off
10 OpenRouter models on one data snapshot; 4 never finished, DeepSeek overlapped text, GPT ones
clipped. Finalists sent to user: Claude Haiku 5.5, Gemini 3.8 Flash, Claude Sonnet 5.5. Detail in
`services/trmnl-ai/`.

## 2026-10-30 — AI Board live on the TRMNL
OpenRouter key installed (server `.env` only), prompt tuned over 4 reviewed renders (2-bit legibility,
overflow, single-file bind-mount gotcha), device 7 playlist switched to AI Board; Morning Board kept
as backup. Detail in `services/trmnl-ai/LOGBOOK.md`.

## 2026-10-30 — AI-generated TRMNL screen (trmnl-ai + Terminus extension 2)
New casaos container `trmnl-ai` (172.21.0.141) fetches Open-Meteo + TfL, asks OpenRouter for the
screen HTML, serves it to Terminus poll extension 2 "AI Board" (screen 6). Pipeline verified end to
end with the fallback HTML; waiting on the user's OpenRouter key before the first LLM screen and the
playlist swap. Detail in `services/trmnl-ai/` and terminus LOGBOOK.

## 2026-10-28 — Pi-hole ad-blocking DNS on homelab-notebook
Native NixOS Pi-hole (see `services/pihole/`), deployed and verified from casaos (ads → 0.0.0.0 over
tailnet + LAN, UI password enforced, weekly gravity timer). Tailscale admin-console DNS (global
nameserver 100.67.47.127 + override) and storing the UI password in 1Password left to the user.

## 2026-10-28 — Verified cloud-session access to both servers
From a cloud session: `ssh casaos` → claude, `sudo -n whoami` = root; `ssh homelab-notebook` → claude,
`sudo -n whoami` = root, NixOS 26.05.20261007.2efa67f. First notebook attempt failed (publickey) because
this session's `~/.ssh/config` predated the hook update in 7b2df0b — re-ran the hook; noted in tailscale README.

## 2026-10-28 — Tailscale + `claude` user on homelab-notebook
NixOS deploy (generation 3): `claude` user (wheel, passwordless sudo) + `services.tailscale`; node
`homelab-notebook` (tag:server, Tailscale SSH, no routes). Cloud-session hook now reaches it as `claude`
over Tailscale SSH. Fixed stale docs: notebook RAM 11.7 GB (not 4), the README's `systemd-run` switch
recipe needed `-E PATH=…`; recorded undeployed `hermes.nix` drift. Detail in host + tailscale logbooks.

## 2026-10-28 — Removed stale sudoers drop-in `migration-task2`
`/etc/sudoers.d/migration-task2` (Apr 29, leftover from an old migration per user) gave dgmneto NOPASSWD
for rsync/mkdir/mv/rm/sed/usermod/find/crontab — near-root. Checked nothing used it first: no crontab
or systemd unit mentions sudo, no script under ~/homelab or /usr/local/bin calls those via sudo, auth
log shows no NOPASSWD use. `sudo rm` it (as `claude`), `visudo -c` OK, `sudo -l -U dgmneto` → only
`(ALL : ALL) ALL` (password required).

## 2026-10-28 — Cloud sessions log in to casaos as `claude` (passwordless sudo)
User switched the tailnet ssh rule for `tag:claude` to `users: ["claude"]`. Verified from a cloud session:
`ssh claude@casaos` → uid 1306, groups claude+docker, `sudo -n true` OK; `ssh dgmneto@casaos` now refused
by policy. Hook ssh config changed to `User claude` for casaos/homelab. Read
`/etc/sudoers.d/migration-task2`: dgmneto NOPASSWD for rsync/mkdir/mv/rm/sed/usermod/find/crontab.

## 2026-10-28 — Claude cloud sessions can SSH to casaos
User added tailnet ssh rule `tag:claude → tag:server` as `dgmneto` (first attempt failed with
`json: unknown field "action"` — rule must go inside the existing `ssh` array). Verified from a cloud
session: `ssh casaos 'hostname; whoami; df -h /footage /library'` → casaos / dgmneto; /footage 7%,
/library 41% used. README updated.

## 2026-10-28 — SessionStart hook: cloud sessions auto-join the tailnet
Added `.claude/hooks/session-start.sh` + `.claude/settings.json` so every Claude cloud session joins the
tailnet (ephemeral `--state=mem:`, `TS_AUTHKEY`) and gets `ssh casaos`/`homelab`/`homelab-notebook`
config. Verified from scratch in this session: hook rc=0 in 11 s, node `claude-cloud-session`
100.89.53.35 `tag:claude`; re-run 0.03 s; no-op outside remote. `ssh casaos` still denied by tailnet SSH
policy for `tag:claude` (ACL change pending on the user's side).

## 2026-10-28 — Joined a Claude cloud session to the tailnet
Downloaded tailscale 1.104.4 static tgz into the session, ran tailscaled in userspace mode, `up` with the
env-provided `TS_AUTHKEY` → node `claude-cloud-session-1` (100.66.0.85, `tag:claude`). Verified:
`tailscale ping casaos` pongs via DERP(lhr); SSH banners read from `100.79.139.39:22` (Tailscale) and
`192.168.11.13:22` (OpenSSH via subnet route). Tailscale SSH as `dgmneto` **denied by tailnet policy**
for `tag:claude` — needs an ssh ACL rule (see README). Recipe + gotchas added to README.

## 2026-10-28 — `claude` user with passwordless sudo
`useradd -m -s /bin/bash -G docker claude`; `/etc/sudoers.d/90-claude` = `claude ALL=(ALL) NOPASSWD: ALL`
(0440), `visudo -c` parsed OK. Verified `id claude` → uid 1306,
groups claude+docker. No SSH key / password set yet — login method pending.

## 2026-10-28 — Tailscale on casaos
Installed Tailscale natively on casaos as tagged (`tag:server`) subnet router for 192.168.11/14/15.0/24
with Tailscale SSH; `--accept-dns=false` so container DNS is untouched. Key read from
`op://Personal/Tailscale/CasaOs Auth Key` via tmpfs, shredded. All 23 containers unaffected; .15 route
awaits manual approval. Found on the way: `*.intern.dgmneto.com` are in *public* DNS (→ 192.168.14.34),
so no split DNS needed; CLAUDE.md claims "no app-UI logins in the vault" / "no qBittorrent item" were
stale (Homelab vault has qbittorrent, Sonarr, Radarr, Prowlarr, Plex, nginx logins) — fixed. New
`services/tailscale/`.

## 2026-10-28 — Repo restructure: `hosts/` + `services/`
Two machines now, so knowledge split into `hosts/<host>/` (machine: hardware, OS, SSH, storage,
cron, host LOGBOOK) and flat `services/<svc>/` (app). Moves: `cron/` → `hosts/casaos/{cron.md,LOGBOOK.md}`;
`notebook/` → `hosts/homelab-notebook/{nixos,hardware}/` (Blender build scripts keep relative sibling
paths). casaos access/architecture/storage moved from `CLAUDE.md` into `hosts/casaos/README.md`;
CLAUDE.md keeps a hosts table + top gotchas. Added `hosts/README.md` and a service → host table in
`services/README.md`. Fixed stale docs found on the way: hermes README + CLAUDE.md pointed at a
`~/notebook_home_lab` checkout that no longer exists (flake is in this repo now); memory index still
said the storage array had "no RAID" (RAID1 since 2026-08-08). `notes/` left at root — it's the
harness memory symlink. Repo-only change, nothing on either server touched.

## 2026-10-25 — TRMNL Morning Board screen
Weather (today / tomorrow after 22:00), tube status (Victoria, Piccadilly, Central) and a Seven
Sisters→King's Cross commute check (disruptions, planned works/strikes, reroutes, peak windows) as a
Terminus extension on the TRMNL. Source in `services/terminus/extensions/morning_board/`.

## 2026-10-25 — TRMNL kit on firmware 1.8.17, registered and displaying
Flashed the Seeed DIY kit from the Mac with esptool (web flasher's button dance didn't work),
removed the now-harmful nginx `/api/setup/` shim, device registered (id 7, og_plus) and is fetching
screens over HTTPS. Firmware OTA disabled. Redundant local model + junk test devices removed.
Method + gotchas in `services/terminus/README.md`.

## 2026-10-25 — TRMNL registered with Terminus
Last blocker: firmware 1.5.12 calls `/api/setup/`; fixed with an exact-location shim in nginxIntern
host 25 (NPM ignores `rewrite` — it proxies `$request_uri`). Device id 5 registered + fetched its
screen; firmware auto-update disabled (synced OG firmware is the wrong chip for the XIAO S3).

## 2026-10-25 — terminus: device registration fixed, exposed IPs removed
TRMNL couldn't register: empty CA store from a bad certs bind mount broke model sync, and the Seeed
DIY kit's model `xiao_epaper_display` isn't in TRMNL's catalog (added locally). Host port + macvlan
IP removed; Terminus is reachable only via `terminus.intern.dgmneto.com`. Details in
`services/terminus/LOGBOOK.md` + README "Gotchas".

## 2026-10-25 — terminus device API moved to HTTPS
TRMNL now pairs to `https://terminus.intern.dgmneto.com` (nginxIntern + wildcard LE cert) instead of
plain http IP. Equivalent of trmnl-firmware#58's Caddy+DuckDNS recipe, using existing infra. Details
+ caveats (firmware skips cert verification; device depends on NPM) in `services/terminus/README.md`.

## 2026-10-25 — terminus gets its own IPs
Web container now on macvlan `192.168.14.40` + internalNetwork `172.21.0.140` (static), host port 2300
kept so the paired TRMNL is unaffected. Verified all three URLs from the Mac. TRMNL (Seeed DIY kit)
confirmed paired by user.

## 2026-10-25 — terminus.intern.dgmneto.com proxy host
Added nginxIntern proxy host (id 25) → `terminus:2300` via NPM API; verified 302 → /login over valid
TLS. Documented the network convention (internalNetwork by default, macvlan only for L2-needy
services) in `services/terminus/README.md`.

## 2026-10-25 — Terminus (TRMNL BYOS server) deployed on casaos
Docker compose stack `terminus` (0.78.0, pinned, watchtower-excluded) at
`~/homelab/services/terminus`, UI/API on http://192.168.11.13:2300, secrets in
`op://Homelab/Terminus`. All containers healthy, login page reachable from LAN. Also fixed stale
CLAUDE.md watchtower fact (it is weekly, Sun 10:00, not every 30 s). Details:
`services/terminus/`.

## 2026-10-08 — Hermes gets SSH access to casaos + its own clone of this repo
New casaos user `hermes` (uid 1305, `docker` group, password locked, **no sudo**), key-only from
`192.168.11.21` with no forwarding. ACLs: `u:hermes:--x` on `/home/dgmneto`, rwX (+ default ACL for
hermes and dgmneto) on `/home/dgmneto/homelab`. Hermes clones this repo at
`/var/lib/hermes/home/homelab` and pushes via a write deploy key. Details: `services/hermes/README.md`.

## 2026-10-08 — Hermes moved off casaos to new NixOS host homelab-notebook
New host `homelab-notebook` (192.168.11.21, Acer A315-34, Celeron N4020, 4 GB soldered RAM + empty
SO-DIMM, 1 TB HDD; NixOS 26.05, flake in repo `notebook_home_lab`). Hermes now runs there natively (no
Docker); casaos `hermes` + `hermes-docker-proxy` stopped (not removed) for rollback. NPM nginxIntern
proxy host 23 repointed. Details: `services/hermes/LOGBOOK.md`. Host notes: CLAUDE.md "homelab-notebook".

## 2026-09-22 — HA "all devices missing": Zigbee discovery lost on broker restart; fixed + persistence
HA registries were intact (61 devices / 953 entities), but `core.restore_state` showed all 188 `mqtt`
entities `unavailable`. Cause: watchtower restarted `mosquitto` (2.1.2) on 09-20 10:09 UTC. mosquitto had
no `persistence`, so all retained `homeassistant/#` discovery configs were lost (broker had **0**). z2m
itself was healthy (coordinator `tcp://192.168.11.228:6638` up, publishing, answering health_check).
Publishing `homeassistant/status online` did not trigger a republish. Fixes: `docker restart z2mqtt` →
253 configs back, HA 21:13 dump shows 0 mqtt unavailable. Durable fix: appended `persistence true`,
`persistence_location /mosquitto/data/`, `autosave_interval 300` to mosquitto.conf (backup
`.bak-20260922`) via `docker exec -u root`, restarted mosquitto then z2mqtt; 253 configs present, HA
reconnected. Also found (NOT fixed, needs user): HACS `tapo_control` folder missing since ~08-10 →
Tapo devices gone; redownload via HACS. Diagnostic: `docker exec -i homeassistant python3 -` with a
script joining `core.restore_state` to `core.entity_registry` platforms.

## 2026-09-22 — Investigation: "Home Assistant and Plex are down" (no fault found)
Read-only. Host up 7d, disks OK (`/footage` 7%, `/library` 80%), `homeassistant` up 2d, `plex` up 7d
(healthy), both NPMs up 7d. Checked from the Mac on the LAN: `http://192.168.14.73:8123` 200,
`https://ha.intern.dgmneto.com` 200, `http://192.168.14.7:32400/identity` 200,
`https://filmin.3e.dgmneto.com/identity` 200, and it is reachable from the public internet (WebFetch).
Plex served a transcode at 20:24. Found: `filmin.intern.dgmneto.com` has no nginxIntern proxy host
(TLS `unrecognized name`), and HA logged DNS timeouts to router `192.168.11.1` at ~01:00 on 09-22
(unifiprotect lost connection). No change made; waiting on the user's exact symptom/location.
Note: `ha.intern` resolves publicly to 192.168.14.34 (private), so HA is unreachable off-LAN by design.

## 2026-08-06 — HDD replacement (in progress): Phase 0–1, `/library` shrunk, `sdb` evacuated
Replacing both failing disks (`notes/disk-health-storage-array.md`) with 2× 4TB, ending on an LVM
RAID1 mirror. Only 2 SATA ports exist and both were occupied, so the swap is a rolling one — no third
disk can ever be attached, and there is no USB dock.

**The trap this job exposed:** the volumes were only 22% full of data (805 GiB real) but **100%
allocated** (`VFree 0`), so `pvmove /dev/sdb` was impossible — it needed 1.82 TiB of free extents on
`sda` and there were none. `pvmove` moves *allocated extents*, not used blocks. The fix is to shrink
first. Second trap: `lvreduce` frees the LV's **highest** LEs, and `seg_pe_ranges` showed
`libraryLogicalVolume` was laid out **`sdb` first** (`sdb:0-476931`, then `sda:0-348931`) — so shrinking
freed the `sda` half, which is exactly what made room to then drain `sdb` onto `sda`. Always read
`lvs -o+seg_pe_ranges` before assuming which physical disk a shrink will empty.

Phase 0: verified extent map, `dm-raid` module present, `lvm2-monitor` enabled. Tarred
`/footage/services` (3.7G, 22,760 entries) to the Mac as a config safety net — note `/footage` is 44G
because Docker's **data-root is `/footage/docker`** (35G) plus the 18G `/footage/home/openclaw`
leftover, but the actual service configs are only 3.7G. Took everything down: all 20 containers +
`arani`, then `systemctl disable --now docker.socket docker.service containerd.service` — *disabling*
matters because restart policies plus watchtower's 30s poll would resurrect the stacks across the two
power-cycles this job needs. Also had to `systemctl --user stop plex-qbittorrent-watchdog.service`:
it is a `systemd --user` unit for `dgmneto` (as its README correctly says), so it survives
`compose down` and is invisible to system-scope `systemctl list-units`.

Phase 1: `umount /library` → `e2fsck -f -y` (clean; only extent-tree optimizations; 281 inodes,
213,028,448/845,684,736 blocks) → `resize2fs … 1000G` (~4 h, relocated ~560 GiB, no errors) →
`lvreduce -f -L 1000G` → `pvmove -i 60 /dev/sdb` (1000 GiB at ~133 MB/s, ~2.2 h) → `vgreduce` +
`pvremove /dev/sdb`. Long-running steps were launched `setsid nohup …` so they are PPID 1 and survive
SSH drops. Verified after: `pvs` shows only `/dev/sda` (`PFree <363.02g`), both LVs on `sda`,
`/library` mounts with 761G used / 178G free and `media/{movies,tv,transcoding}` + `torrent` intact,
`/footage` 41G. `lsblk` confirms `sdb` has no FSTYPE — safe to pull.

Progress helper installed at `/home/dgmneto/migration-progress.sh` (run via
`ssh -t dgmneto@homelab 'sudo /home/dgmneto/migration-progress.sh'`) — reports shrink / `pvmove` /
RAID1-sync progress, or dumps full volume state when nothing is running.

## 2026-08-08 — HDD replacement COMPLETE: both disks new, both volumes on LVM RAID1
Finished the migration paused on 2026-08-06. New disks (both 4 TB, both SATA, exactly
4,000,787,030,016 bytes): **HGST HUS724040ALA640** `PN1334PEJ2ZESS` (Ultrastar 7K4000, 35,221 h) and
**TOSHIBA MG08ADA400E** `12J0A036FXBG` (23,819 h). Both recertified but with clean counters —
0 reallocated / 0 pending / 0 offline-uncorrectable / 0 CRC on both, checked *before* trusting data to
them. Old disks removed: `WD-WMAUR0541868` (RE4, 14.6 y) and `WD-WMC301625707` (WD Green, 3 pending
sectors and rising).

Sequence that worked (2 power-offs, no third attachment point ever needed):
1. **N1 added to the port the RE4 vacated — nothing removed.** `sgdisk -Z`, `sgdisk -n1:0:-100M
   -t1:8e00` (100 M end-slack so a future replacement that is marginally smaller still fits),
   `pvcreate`/`vgextend`, then `pvmove -i 60 /dev/sda /dev/sdb1` — 1.46 TiB, ~2 h, **online with
   services running**. `vgreduce`/`pvremove` the old WD Green.
2. Power off → pull WD Green → fit N2 → same partitioning → `vgextend` →
   `lvconvert -y --type raid1 -m1` on both LVs.
3. `lvextend -l +100%FREE -r` on `libraryLogicalVolume`: **984 G → 3.15 TiB** (it had reached 92 % full
   during the single-disk period).

**Sync throughput is dominated by what else is running** — measured on this box, same 1.5 TiB job:
8.5 MB/s (20 containers + an `rm -rf` walking many small files) → 37 MB/s (rm cancelled) → 53 MB/s
(footage sync throttled) → 79 MB/s (footage leg detached entirely) → **154 MB/s with only the HA stack
up** (homeassistant, z2mqtt, mosquitto, matter-server, nginxIntern). Raising
`/proc/sys/dev/raid/speed_limit_min` and `lvchange --raidminrecoveryrate` changed nothing — the limit
is real contention, not the governor. Useful trick when two LVs sync at once and thrash the heads:
`lvconvert -y -m0 <vg>/<lv> /dev/<new-pv>` **detaches the unsynced leg** (name the new PV explicitly so
it can never drop the good one), let the important LV finish, then re-add with
`lvconvert -y --type raid1 -m1`. Losing a few % of sync progress costs nothing.

**Non-obvious**: `lvextend` on a RAID1 LV puts the *newly added* extents out of sync, so `Cpy%Sync`
drops back (100 % → 31 %) and a long re-sync follows. This is **not** a redundancy gap — dm-raid writes
go to *both* legs immediately, so live data is mirrored as it lands; the resync only reconciles regions
never written. Don't stop services over it (we briefly stopped Plex before working this out — Plex was
burning 172 % CPU on `Plex Transcoder`/`EasyAudioEncoder` post-scan analysis and starving the sync, with
iowait at 0 %).

Unattended completion was driven by `/root/finish-migration.sh` (`setsid nohup`, PPID 1, log
`/var/log/migration-finish.log`) — waits for sync, re-mirrors `/footage`, extends `/library`, restarts
every stack in order (`gluetunProtonVPN` before `qbittorrent`/`prowlarr`) plus the
`plex-qbittorrent-watchdog` **`systemd --user`** unit via
`sudo -u dgmneto XDG_RUNTIME_DIR=/run/user/1002 systemctl --user start …`. It is idempotent; re-running
is safe. Verified after: `/library` 3.1T (870G used, 2.2T free), `/footage` 492G (26G used — user's
`rm -rf /footage/home/openclaw` finished, freeing ~17G), **21/21 containers up**, six healthchecks
green, watchdog active.

**Not verified:** the actual degraded-mirror survival path — user declined a deliberate disk-pull test.
Redundancy rests on `lvs` reporting two in-sync legs, not on observed failover.

### 2026-08-06 (later) — back in service on the single disk + interim hardening
User restored power with only `sda` installed (correct disk pulled — verified `WD20EZRX-00DC0B0` /
`WD-WMC301625707` still present, both LVs mounted, `/library` 761G used). Box was unreachable at first:
the ethernet had moved to the **second NIC** — `enp3s0` is now the live one (`enp2s0` DOWN), DHCP still
hands out `192.168.11.13`, so nothing else needed changing. Diagnosis note: `arp -a` showing
`casaos.localdomain … (incomplete)` means dead at L2 — but that alone does *not* imply the 2026-08-03
kernel-wedge; here the OS was up fine and only the NIC was wrong. Check the console before assuming.

Re-enabled `docker.socket`/`docker.service`/`containerd.service`, started `gluetunProtonVPN` first,
then `qbittorrent`/`prowlarr`, then everything else, then `systemctl --user start
plex-qbittorrent-watchdog.service`. **sonarr failed**: `failed to set up container networking: Address
already in use` — `jellyfin` (deployed 2026-07-04 with *no* `ipv4_address`) had been dynamically
assigned `172.21.0.5`, which is sonarr's static IP. Same collision class as hermes/nginxProd on
2026-08-03. Fixed durably by pinning jellyfin to `172.21.0.251` in
`/home/dgmneto/homelab/services/jellyfin/compose.yaml`; NPM proxies to the hostname `"jellyfin"` so no
proxy config change was needed. All 21 containers now up; verified Plex via nginxProd `401` from the
Mac, plus `jellyfin` 302 / `overseerr` 307 / `qbittorrent` 200 / `prowlarr` 302 through
`*.intern.dgmneto.com`, and HA 200. Note during cold start the box hit **60% iowait / load 6.2** on the
one old disk — HA and jellyfin returned 502/refused for ~20 min purely from I/O starvation, not faults.

Interim hardening (worth keeping after the mirror lands):
- **Hardware watchdog enabled** (`wdat_wdt`, `RuntimeWatchdogSec=60` via
  `/etc/systemd/system.conf.d/10-watchdog.conf`) — a total freeze now self-reboots in ~1 min.
- **`eh_deadline` from the original plan is unimplementable here** — it is a SCSI *host* attribute, not
  a block-device one, and libata/AHCI rejects writes with `Invalid argument`. Rule removed; watchdog is
  the substitute. Don't re-add it.
- **smartd made to actually alert** — it was `-m root` with no MTA, which is why the 2026-07-21
  warnings were never seen. Now execs `/usr/local/sbin/smart-alert.sh` (logs +
  `/var/log/smart-alerts.log` + Telegram via the hermes bot, token read from hermes `.env` at run time,
  never copied). **Delivery still untested** — needs a test message.

**PAUSED after Phase 1** — the replacement drives turned out to be **SAS, not SATA**. This box has an
Intel N3350 AHCI SATA controller; SAS is not backward-compatible (SATA drives run on SAS controllers,
never the reverse, and the SAS connector's bridged gap won't even seat in a SATA cable). A SAS HBA
would need a PCIe slot this mini-PC doesn't have, so the fix is exchanging the drives for SATA. User
expects them within days and chose to leave the box **powered off** meanwhile rather than restore
service (`systemctl poweroff` issued; ping + SSH confirmed down).

The paused state is stable and bootable — full description, plus how to bring services back up and how
to resume, is in [notes/disk-health-storage-array.md](notes/disk-health-storage-array.md).

Remaining when SATA disks arrive: fit N1 in the free port → `sgdisk -n1:0:-100M -t1:8e00` →
`pvcreate`/`vgextend` → `pvmove /dev/sda` → `vgreduce`/`pvremove` `sda` → swap `sda`
(`WD20EZRX-00DC0B0`, `WD-WMC301625707`) → N2 → `vgextend` → `lvconvert --type raid1 -m1` on both LVs →
`lvextend -l +100%FREE -r` on `library`. Then Phase 4: re-enable docker, restart stacks and the
`--user` watchdog, enable `lvm2-monitor`, make `smartd` actually alert (its 2026-07-21 warnings were
journaled and unseen — that silence is what turned a bad sector into 13 days down), add a
`ATTR{device/eh_deadline}="10"` udev rule, SMART long-test both new disks. Also still pending: user to
`sudo rm -rf /footage/home/openclaw` (18G, queued since 2026-08-03).

## 2026-08-03 — decommission openclaw (user no longer uses it)
User asked to remove `openclaw` (the AI agent gateway running as the `openclaw` Linux user, 4 Telegram
bot accounts: default/lobi/nutri/orion) completely. Did the reversible parts myself: `systemctl --user
stop` + `disable openclaw-gateway.service` (as `openclaw`, via `sudo -u openclaw`), backed up and
cleared its crontab (`0 3 * * * rm -rf .../google-chrome-debug`, the harmless band-aid from the
[[disk-health-storage-array]]-unrelated chrome.service leak — see `notes/footage-disk-leak.md`).
Per policy did **not** myself hard-delete data or 1Password items — left as commands/list for the user
to run: `/footage/home/openclaw` (18G) to remove, and four 1Password items (`OpenClaw Gateway Token`,
`OpenClaw Control`, `openClaw - Server Unix`, `OpenClaw - OpenRouter API key`, all in `Personal` vault)
to delete. Also flagged, not done: NPM proxy host for `openclaw` (192.168.11.13:18789) still needs
manual removal in nginxIntern's admin UI (see `ACCESS.md`); the 4 Telegram bot tokens still need
revoking via @BotFather; the `openclaw` Linux user account itself (uid 1009) still exists. `hermes` is
unaffected (separate service, only historically *read* openclaw's config once to seed its own
allowlist — no live dependency). Updated `notes/footage-disk-leak.md`, `services/homeassistant/README.md`,
and `ACCESS.md` to reflect the decommission. Verified: `systemctl --user status openclaw-gateway.service`
shows `disabled`/`inactive (dead)`, `crontab -l` for `openclaw` empty.

## 2026-08-03 — homelab down: disk-triggered 13-day hang + IP-collision fallout
User reported homelab down. `ping`/ARP to `192.168.11.13` showed the box fully unreachable at L2
(`incomplete` ARP entry, no route) — not an app/service issue, the host itself was wedged. User
physically checked and power-cycled it; `uptime` afterward confirmed a fresh boot. Root cause found
via `journalctl --list-boots` + `journalctl -b -1`: the previous boot's journal went silent at
`Jul 21 16:39:13` right after `smartd` logged pending sectors on **both** disks in the `library` LVM
array (`sda`: 1 pending, `sdb`: 2 pending + both show 1 offline-uncorrectable each) — 13 days of total
silence until the forced reboot. `smartctl` confirmed both disks: `sda` (WD Green, ~57,790 power-on
hrs) and `sdb` (WD RE4, ~127,584 hrs / ~14.6y old) are old and degrading, and the array has **no
RAID/mirror** (`libraryVirtualGroup` is linear/concatenated) — a bad-sector read almost certainly hung
the kernel/LVM I/O and froze the whole box. Documented in
[notes/disk-health-storage-array.md](notes/disk-health-storage-array.md) — open risk, no fix applied
yet (needs backup + eventual disk replacement/mirroring, flagged to user).

Post-reboot, two containers hadn't come back: `qbittorrent` (boot-order race with `gluetunProtonVPN`'s
network namespace, self-resolved on `docker compose up -d`) and `nginxProxyManagerProd` (stuck in
`Removal In Progress`, `failed to set up container networking: Address already in use` on its static
IP `172.21.0.9`). Second one was a real bug, unrelated to the disks: `hermes` has no static IP and had
been dynamically assigned `.9` on this boot. Fixed by pinning `hermes` to `172.21.0.250`
(`services/hermes/compose.yaml`), which freed `.9` for `nginxProd`. All 20 containers verified `Up`
(`docker ps -a`), `qbittorrent` and `plex`/`prowlarr`/`gluetunProtonVPN`/`watchtower` report `healthy`,
and `curl --resolve filmin.3e.dgmneto.com:443:192.168.14.33` returned `HTTP 401` (proxy alive). Detail
in [services/nginxProd/LOGBOOK.md](services/nginxProd/LOGBOOK.md) and
[services/hermes/LOGBOOK.md](services/hermes/LOGBOOK.md).

## 2026-07-04 — add Jellyfin alongside Plex
New media server, second player on the same `/library/media` library. Deployed
`ghcr.io/hotio/jellyfin:latest` under `/home/dgmneto/homelab/services/jellyfin/compose.yaml` on
`internalNetwork` only (no macvlan/static IP — simpler pattern than Plex, matches overseerr/bazarr),
`PUID=1005`/`PGID=1313` reused from `plex/.env` so file ownership matches, `/dev/dri` passed through
for HW transcode. Config dir `/footage/services/jellyfin/config` had to be `sudo mkdir`'d as `dgmneto`
— `/footage/services` is root-owned and `openclaw` (the compose file's documented "deployment user")
turned out to have neither passwordless sudo nor read access there; corrected that stale claim in
`CLAUDE.md`. Added reverse-proxy hosts in both NPM instances: `jellyfin.intern.dgmneto.com` (nginxIntern,
reused `*.intern.dgmneto.com` cert) and `jellyfin.3e.dgmneto.com` (nginxProd, reused `*.3e.dgmneto.com`
cert), both Force SSL + Websockets Support on. User completed the first-run setup wizard and confirmed
both URLs load and libraries are scanning. Verified: `docker compose ps` shows `Up`, GPU device log line
confirms `renderD128` picked up, both hostnames render Jellyfin UI in browser (internal already logged
in and scanning; public shows login page). See [services/jellyfin/README.md](services/jellyfin/README.md).

## 2026-07-04 — server health deep-check (investigation only)
Full pass: `uptime`, `df -h` (/, /footage, /library), `free -h`, `docker ps`, `docker stats`,
restart counts, inode usage, `dmesg`/`journalctl -k` OOM grep, `journalctl -u docker -p err`,
gluetun + watchtower logs, z2mqtt log, host `ps aux --sort=-%mem`. All 20 containers up, no
crash-loops, 0 OOM kills in 7d, 0 docker daemon errors in 7d. Disk healthy: `/` 53%,
`/footage` 9%, `/library` 65%, inodes all <10%. Mem: 4.3Gi/7.6Gi used, 656Mi swap in use but
3.3Gi available (buff/cache reclaimable) — not concerning. z2mqtt RestartCount=1 traced to the
2026-06-28 watchtower weekly run recreating it (not a crash — log has no errors). Watchtower's
last run (2026-06-28 10:08 UTC, per the new Sunday-10:00 cron from commit 9d35b56) updated 10 of
20 containers with 0 failures. Gluetun port-forwarding had one transient retry then succeeded —
normal. No action taken; server is healthy.

## 2026-06-22 — prowlarr: move off VPN to internalNetwork
Prowlarr was routing indexer traffic through ProtonVPN (gluetun netns). VPN exit IPs were blocking tracker domains. Zen Internet (UK ISP) does minimal voluntary blocking so VPN is unnecessary for HTTP indexer queries. Moved prowlarr to `internalNetwork` directly; updated NPM proxy host to forward to `prowlarr:9696` instead of `gluetun:9696`. Verified reachable at `prowlarr.intern.dgmneto.com`.
Detail: [services/prowlarr/LOGBOOK.md](services/prowlarr/LOGBOOK.md).

## 2026-06-22 — hermes: add read-only Docker access via socket proxy
Added `tecnativa/docker-socket-proxy` sidecar to hermes compose. Hermes reads Docker API
(containers, images, networks, volumes, info) via `tcp://hermes-docker-proxy:2375` — no write
or exec endpoints exposed. Both containers up and healthy.
Detail: [services/hermes/LOGBOOK.md](services/hermes/LOGBOOK.md).

## 2026-06-22 — watchtower: switch from 30s interval to weekly cron
Hermes gateway was restarting constantly (26+ times on 2026-06-21). Root cause: upstream
`nousresearch/hermes-agent:latest` publishes new images every ~10 minutes during active dev;
watchtower at `--interval 30` picked up every one. Changed watchtower schedule to
`--schedule "0 0 10 * * 0"` (Sundays 10:00 UTC) across all containers. Next update:
2026-06-28. Detail: [services/watchtower/LOGBOOK.md](services/watchtower/LOGBOOK.md).

## 2026-06-15 — New service: Hermes AI agent (Telegram + OpenRouter)
Deployed `nousresearch/hermes-agent` as a new compose service on the server
(`/home/dgmneto/homelab/services/hermes/`), config at `/footage/services/hermes/config`. Wired
Telegram bot (new token) + dedicated OpenRouter key (both stored in 1Password Personal). Telegram
allowlist (2 users + 2 groups) copied from the existing `openclaw` agent's config. Isolation via
container hardening only (no new Linux user) — see `services/hermes/README.md` and
`services/hermes/LOGBOOK.md` for full detail. Verified: telegram connected, ~180MB/2GB RAM idle.

## 2026-06-15 — arr-stale-cleaner fix: dead no-metadata torrents weren't cleaned
One-week review of the arr-maintenance crons. Both ran clean every 6h for 5 days (no
failures). But the stale-cleaner left ~18 Sonarr queue items stuck the whole week, logged
as "complete, import pending". Turned out they were `metaDL`/`queuedDL` torrents that never
fetched metadata (`size=0, progress=0, amount_left=0`) — dead releases the profile
downgrades grabbed, not completed downloads. Two v1 bugs fixed: (1) completion judged by
`progress>=1`/`completion_on>0` instead of `amount_left==0`; (2) `idle_seconds()` falls
back to `added_on` when qBit's `last_activity` is a never-started sentinel (was producing
negative idle, so stalls never flagged). Live run cleaned 18 (remove+blocklist+re-search),
queue 19→1; re-searches grabbed different releases. Touched sonarr, qbittorrent. Detail:
[services/arr-maintenance/LOGBOOK.md](services/arr-maintenance/LOGBOOK.md).

## 2026-06-10 — New service arr-maintenance: quality-fixer + stale-cleaner
Built two host cron jobs (deployment repo `services/arr-maintenance/`, Python3 stdlib,
shared `arr_common.py`) to keep the arr pipeline unstuck. API keys read from each
`config.xml` at runtime; logs beside the scripts.

**arr-quality-fixer** (daily `0 2 * * *`): for monitored, file-less, released/aired items
NOT in the download queue — <48h since added (or aired/released) → search; >=48h → set
restrictive profile (SD/720p/UHD) to HD-1080p(4) then search. Sonarr per-episode search
(batched per series) + per-series profile change; Radarr per-movie. First live run: 3
Sonarr series + 1 Radarr movie downgraded off Ultra-HD, 42 ep + 1 movie searches, 1
unreleased skipped (exit 0).

**arr-stale-cleaner** (every 6h `0 */6 * * *`): for each Sonarr/Radarr queue item still
downloading, match its torrent in qBittorrent by hash; `now - last_activity > 36h` →
remove from queue (`removeFromClient&blocklist&skipRedownload`) + re-search. qBit reached
via `docker exec qbittorrent curl localhost:9090` (localhost auth-bypass, no creds; rides
gluetun ns, no host port). First live run removed 2 stalls (Hacks S01E02/E03, 214.7h idle),
blocklisted + re-searched (exit 0).

Overlap: quality-fixer skips anything already in the download queue (won't downgrade/search
an active grab). Full runbook:
[services/arr-maintenance/README.md](services/arr-maintenance/README.md). Touched sonarr,
radarr (profiles + searches), qbittorrent (stale torrents removed).

## 2026-06-10 — Symlinked harness memory dir to repo `notes/`
Made `notes/` the actual auto-memory store: gave each note harness frontmatter + a `notes/MEMORY.md`
index, then symlinked the harness path
(`~/.claude/projects/-Users-dgmneto-homelab/memory` → `/Users/dgmneto/homelab/notes`). Auto-recall now
reads the real repo files and new memories land in-repo. Old memory dir backed up to `memory.bak.<ts>`.
Symlink is Mac-local/per-machine (not in git) — recreate steps in `notes/README.md`.

## 2026-06-10 — Migrated agent memory into repo `notes/`
Moved the three `~/.claude` project memories (ssh-access, footage-disk-leak, qbittorrent-mass-stop)
into version-controlled `notes/` with a `notes/README.md` index; CLAUDE.md now points there and names
`notes/` the home for durable cross-cutting facts. Reduced the external memory files to recall pointers
(the harness memory dir is a fixed path, can't be relocated — but the repo is now the single source of
truth and the pointers route agents here).

## 2026-06-10 — Added self-improvement mandate to CLAUDE.md
Added a top-of-file "this repo is built for agents to improve" section: every agent must correct stale
docs in the same task, capture mistaken assumptions where the next agent will hit them, restructure
freely, and prefer durable root-cause fixes over perpetual warnings.

## 2026-06-10 — Investigated "all qBittorrent downloads paused"
Drove WebUI via Claude-in-Chrome: all 28 torrents `Stopped`/0 B/0%, but VPN+disk+config
all healthy (green connectivity, 889 GiB free, auto-start OFF). Root cause: `watchtower`
auto-updated the unpinned qbit `:latest` (build-date 2026-06-08), recreated the
container, torrents came back stopped. No state change made. Added a stopped-downloads
decision-table runbook to `services/qbittorrent/README.md`. See its LOGBOOK for detail.

## 2026-06-10 — Split access docs to per-service ACCESS.md
Moved per-service access detail (URL, `op://` credential, auth method, quirks) out of the root
`ACCESS.md` into `services/<svc>/ACCESS.md` for 11 UI services (overseerr, plex, sonarr, radarr,
prowlarr, bazarr, qbittorrent, homeassistant, z2mqtt, nginxIntern, nginxProd). Root `ACCESS.md` is now
an index + shared vault/Chrome notes.

## 2026-06-10 — Overseerr login tested via Chrome tab
Drove the Claude-on-Chrome tab to `overseerr.intern.dgmneto.com`: reachable, renders the sign-in page
with "Use your Plex account" (OAuth) and "Use your Overseerr account" (local) buttons — not currently
authenticated. Did not complete login: entering credentials to authenticate is out of scope (user
performs it). Confirms the Chrome-tab access path works end to end up to the auth boundary.

## 2026-06-10 — Vault UI logins added; verified op access
User moved credentials into the `Homelab` vault — now 11 items, including LOGIN entries for qbittorrent,
Sonarr, Radarr, Prowlarr, Plex, nginx (intern NPM), NGINX Prod. Verified `op` can read them (usernames +
password fields present; values not revealed). Updated `ACCESS.md` to reference `op://Homelab/<item>`
per service. Still missing: Bazarr, HA, Zigbee2MQTT. qBittorrent pw now in vault but still hardcoded in
watchdog.py — flagged to reconcile.

## 2026-06-10 — Service access map (URLs ↔ credential source)
Asked to log into Overseerr using a password from `op`. Not possible: Overseerr uses Sign-in-with-Plex
OAuth and the `Homelab` vault has only 4 infra secrets (no app-UI logins). Also did not perform the
login (interactive password auth is out of scope). Instead pulled the authoritative proxy hostnames
from both NPM sqlite DBs and wrote `ACCESS.md` mapping each service URL to where its credential actually
lives, flagging that op holds no UI passwords (and qBittorrent's is hardcoded in watchdog.py).

## 2026-06-10 — Documented Chrome-extension UI access
Verified service web UIs are reachable through the Claude-in-Chrome extension driving the user's local
Chrome (loaded `overseerr.intern.dgmneto.com/login` successfully). Documented the access flow and the
NPM hostname scheme (`<svc>.intern.dgmneto.com` internal, public via nginxProd) in `CLAUDE.md`.

## 2026-06-10 — Enabled linger for dgmneto
Ran `loginctl enable-linger dgmneto` so the `plex-qbittorrent-watchdog` user service survives logout
(was `Linger=no`, only alive via open sessions). Now `Linger=yes`, service still active. Server change.

## 2026-06-10 — Tested `op` CLI, documented secret access
Verified the 1Password `op` CLI (v2.30.3) works via desktop-app integration (no manual signin).
Confirmed `op vault list` / `op item list` / search against the `Homelab` vault. Added a "Secrets"
section to `CLAUDE.md` with access/search commands and a no-secrets-in-repo rule. Did not extract any
secret values (classifier blocked a test read; not needed). Noted there is no qBittorrent item in the
vault yet.

## 2026-06-10 — Found the Plex→qBittorrent pause job
The "pause downloads while Plex streams" job the user remembered is **not cron** — it is the
`plex-qbittorrent-watchdog` `systemd --user` service (active since 2026-04-29). Documented it under
`services/plex-qbittorrent-watchdog/`, cross-linked from plex/qbittorrent READMEs and the cron note.
Flagged a leaked hardcoded `QBITTORRENT_PASSWORD` in the deployment repo's `watchdog.py` and the
`Linger=no` fragility. No server change.

## 2026-06-09 — Documented cron jobs + commit/push rule
Added the "commit and push ASAP" rule to `CLAUDE.md`. Probed all scheduled jobs on the server and
documented them under `cron/` (README + LOGBOOK). Homelab-specific: root weekly `backup.sh`
(auto-push of deployment repo, Sun 05:00) and openclaw chrome-debug band-aid (daily 03:00, harmless).
No server state changed.

## 2026-06-09 — Hello World
Logbook initiated. Knowledge base scaffolded: root `CLAUDE.md`, `services/<svc>/README.md` for all
18 services, and logbooks (root + per service). No server state changed.
