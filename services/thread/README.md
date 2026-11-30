# thread (Thread mesh + border routers)

The home's single Thread network, used by the 6 tado° X devices (Matter over Thread; see [../matter](../matter/README.md)).
Not a host service: it lives on the border routers below. HA/matter-server reach it over IPv6 on the Default LAN.

| | |
|---|---|
| Network name | `MyHome1662126353` (created by Apple Home) |
| Channel / PAN ID | **25** / `0x92ea` (same 2.4 GHz channel as the Zigbee network on the SLZB-06M, z2m `channel: 25`) |
| Mesh-local prefix | `fd78:ebf6:9d69:4da2::/64` |
| OMR prefix (LAN-routable) | `fde9:b6c5:757::/64`, published by the Apple TV (leader) |
| Credentials (dataset TLV) | HA `/var/lib/hass/.storage/thread.datasets`, source `iOS-app` (synced 2026-11-10 from the HA Companion app), = HA's preferred dataset. **Never print or commit it**; [`tools/push_dataset.py`](tools/push_dataset.py) pipes it straight to an OTBR. |

## Border routers (since 2026-11-24)

| BR | IP / link-local | Thread role | Notes |
|---|---|---|---|
| Apple TV 4K gen 3 "Living Room" | `192.168.11.236`, `fe80::189f:c96:5398:f346` (**changed**; was `fe80::67:28bc:f5ae:b3b6` on 11-06), MAC `c4:f7:c1:12:02:5f` | **leader**, router id 28 (rloc `0x7000`) | Parent of all 6 tado devices (all sleepy end devices). Never run Tailscale on it (see matter README). |
| **homelab-notebook OTBR** (ot-br-posix, `services.openthread-border-router`, [`openthread.nix`](../../hosts/homelab-notebook/nixos/openthread.nix)) + **SLZB-MR5U radio 2 as RCP** | laptop `192.168.11.21` (wpan0); radio at `192.168.11.121:7638` (TCP, via `otbr-rcp-bridge` socat pty) | router, id 27 (rloc `0x6c00`) | Since 2026-11-30. Provides **NAT64** (standby while the Apple TV publishes its own, `ot-ctl nat64 state`). REST `http://127.0.0.1:8081` (localhost only). Before 2026-11-30 radio 2 ran SLZB-OS's on-device OTBR (mode "Thread+OTBR on device", REST `:8080`, no NAT64). |

### Laptop OTBR + MR5U RCP (since 2026-11-30)
- **Radio:** SLZB-MR5U radio 2 (EFR32MG24, fw `20251218` = SL-OPENTHREAD 2.7.2.0) in **RCP mode** (`zb_type` 2, "Matter over Thread" in the UI), TCP **7638**.
  Radio 1 = Zigbee on 6638 (unchanged). The on-device OTBR (`:8080`) is off. Mode switch **without reflashing** (the RCP firmware is the same):
  `curl -X POST -d "idx=1&mode=2&ver=20251218&ch=0" "http://192.168.11.121/api2?action=16"` (`API_WRITE_RADIO_INFO`; `mode=8` = back to on-device OTBR),
  then `curl "http://192.168.11.121/api2?action=4&cmd=3"` (ESP reboot, ~30 s; **stop zigbee2mqtt first**). Radio state: `curl http://192.168.11.121/ha_info`.
- **Host:** `otbr-rcp-bridge` (socat: `/run/otbr-rcp/tty` ↔ `tcp:192.168.11.121:7638`, Upholds the agent) → `otbr-agent` (`--backbone-ifname lan0`, wpan0).
  `ExecStartPost` runs `ot-ctl nat64 enable`. `networking.nat` masquerades `192.168.255.0/24` (NAT64's IPv4 side) out of lan0.
  State (dataset) is in `/var/lib/thread`. If it's ever lost: `services/thread/tools/push_dataset.py push` (defaults to `http://127.0.0.1:8081`), then `ot-ctl ifconfig up; ot-ctl thread start`.
  It attached as child, then router, within ~70 s on the same partition (no new network).
- **NetworkManager `ipv6.route-metric=300`** (in `openthread.nix`): on a BR host the kernel `fde9:b6c5:757::/64 dev wpan0` (metric 256) must beat the other BRs'
  RA route-info routes. NM installed those at 105, so matter-server's traffic went out via the Apple TV. The default route is now metric 300 too.
- **Gotcha, your phone on Thread:** recent iPhones join Thread as a child while the tado/Home app pairs or talks to devices. NoAck storms to a child that answers several TRVs on `:5540` are the phone leaving, not a TRV.
- **Check:** `sudo ot-ctl state` (router), `sudo ot-ctl netdata show`, `sudo ot-ctl nat64 state` (PrefixManager/Translator `Idle/NotRunning` = standby
  because the Apple TV's NAT64 prefix `fde9:b6c5:757:ffff::/96` is in netdata; they go `Active` when it disappears), `ip -6 route | grep fde9` (first line `dev wpan0`).
- HA `otbr` integration URL = `http://127.0.0.1:8081` (was the MR5U `:8080`; edited in `.storage/core.config_entries`, HA stopped).

Other LAN hosts get the OMR route from the BRs' RAs. homelab-notebook, being a BR itself, uses wpan0 directly. **The user wants no custom routing
hacks** (a route-pin timer was added and removed on 2026-11-30 at their request). If the Apple TV's forwarding breaks, the devices hashed to it
(e.g. nodes 7 + 10) go unavailable in HA and the tado app shows no devices. Fix the Apple TV; don't pin routes.

### What depends on the Apple TV (checked 2026-11-30)
| Role | Without the Apple TV |
|---|---|
| Thread **leader** | MR5U (router, same dataset) takes over automatically in ~2 min. |
| **Parent** of the sleepy tado devices | They re-attach to the MR5U by themselves; reseat batteries on any that stick. No re-pairing. |
| **OMR prefix** `fde9:b6c5:757::/64` (published by the Apple TV) | The MR5U publishes its own OMR prefix, so devices get new addresses. matter-server finds them via mDNS/SRP, so it's fine. |
| SRP / mDNS advertising for the devices | MR5U's OTBR does it; devices re-register. |
| **NAT64** | **Since 2026-11-30 the laptop OTBR has NAT64 on standby** (takes over when the Apple TV's prefix leaves netdata; **failover verified 2026-11-30**: Apple TV unplugged 22:18, then the laptop became leader ~70 s later, NAT64 Active ~10 s after that, the OMR prefix became the laptop's `fd8d:6764:ad4d:1::/64`, and all 5 HA nodes re-subscribed within ~3 min; `ot-ctl nat64 counters` showed UDP both ways). The SLZB-OS on-device OTBR had no NAT64, which is why it was replaced. tado's own Bridge X is a BR that gives the devices internet. **Native IPv6 doesn't help:** the OMR prefix is a ULA (`fde9:…`, not internet-routable), and tado's cloud is IPv4-only (no AAAA for my/app/hops/auth/login.tado.com, checked 2026-11-30). **The UDR has no NAT64/DNS64** (nothing in `rest/setting`/`networkconf`). |
| **Apple Home hub** | Apple Home loses the devices unless another hub (HomePod) exists. |

## Gotchas (learned 2026-11-24)
- **Enabling "Thread+OTBR running on device" makes the OTBR form its OWN network** (`OpenThread-ESP`, ext PAN
  `dead00beef00cafe`, mesh-local `fd00:db8:a0::/64`) within ~1 min: it went `detached` → **`leader`**. Immediately
  `PUT /node/state "disable"`, push the Apple dataset, then `"enable"`. It attaches as `child` after ~30 s and becomes
  `router` after ~2 min. Don't leave a second network on the air, and don't let HA's OTBR config flow pick the ESP one.
- The mode switch asks for a **native `confirm()`** ("Confirm flashing firmware Thread Border Router 20251218"). The
  Claude built-in browser auto-dismisses native dialogs (returns false), so nothing happens. Before clicking, run
  `window.confirm = () => true` in the page via `javascript_tool`. The toggle opens an "Enable" modal first.
- The device needs internet for the mode switch (it downloads the RCP firmware).
- The dataset survives a reboot. After a UI reboot it was back as `router` 0xe000 in ~10 s. During that window, pings
  from homelab-notebook to a tado device lost ~10/150 because the ECMP route still points half the traffic at the dead
  BR (RIO lifetime 1800 s; Linux doesn't drop dead nexthops by default). Short reboots are harmless (matter-server
  retries). A **long** MR5U outage would halve LAN→Thread delivery until the RIO expires, so unplug it only briefly or
  disable its Thread first (`PUT /node/state "disable"`).
- Sleepy devices keep their parent until they re-attach, so a new router doesn't change their path right away. All 6
  were still children of the Apple TV right after the join.
- Ping RTTs to the tado devices are **~0.03–3 s (avg ~1.5 s)**. That's their sleepy-end-device poll interval, not link
  quality. Compare **loss** and the Apple TV's MAC counters, not RTT.
- **HA `otbr` integration added 2026-11-24** (URL `http://192.168.11.121:8080`; shortcut:
  `http://192.168.11.21:8123/config/integrations/dashboard/add?domain=otbr`). It kept the OTBR's existing (Apple) dataset:
  partition/rloc unchanged. HA → Settings → Thread now shows preferred network `MyHome1662126353` with **2 border routers**
  (Living Room, SLZB-MR5U). This is visibility/management only. Matter traffic doesn't depend on it. The MR5U is
  also offered as a discovered **SMLIGHT** integration; not added (would only add device sensors).
- The Claude built-in browser pane keeps its own HA session: the user must sign in **in the pane**, not in their Chrome.

## Unplugging / moving the SLZB-MR5U (done 2026-11-24, moved to PoE)
> **Since 2026-11-30 the `:8080` steps below are obsolete** (on-device OTBR off). Now: `systemctl stop zigbee2mqtt otbr-agent otbr-rcp-bridge` → move → `systemctl start otbr-rcp-bridge zigbee2mqtt` (the bridge Upholds the agent; the dataset persists in `/var/lib/thread`).
It is now **both** the Zigbee coordinator and a Thread router/BR. Graceful order:
`ssh homelab-notebook sudo systemctl stop zigbee2mqtt` → `curl -X PUT -H 'Content-Type: application/json' -d '"disable"' http://192.168.11.121:8080/node/state`
(its Thread children re-attach to the Apple TV) → unplug/move → after it answers on `:8080` (~1 min, same DHCP IP) → `-d '"enable"'` (router again in ~40 s,
**new router id**: rloc changed `0xe000` → `0xf800`) → `systemctl start zigbee2mqtt` (log `zigbee-herdsman started (resumed)`; the network lives on the radio).
**Thread children:** 3 battery tado devices that the user reset on 2026-11-24 re-attached as children of the MR5U (`0xe001–3`). After the PoE move all 6
were back on the Apple TV (`0x7000`). The MR5U doesn't expose child IPs/ext addresses over REST, so you can't tell which tado is under which BR from here.

## Measuring quality (before/after method)
1. Node addresses: from the Mac, `dscacheutil -q host -a name <thread-hostname>.local` (hostnames in
   [`tools/nodes.txt`](tools/nodes.txt); re-derive with `dns-sd -L BFABFD88F60E01A6-<node hex> _matter._tcp`).
2. [`tools/mac_ping.sh <label>`](tools/mac_ping.sh) (Mac, Wi-Fi, 30 pings/node) and, wired from homelab-notebook,
   `ssh homelab-notebook "bash -s <label> 2=Name=addr …" < tools/nb_ping.sh` (60 pings/node, plus 7-day matter-server
   counts of `Marked node as unavailable` / `Subscription Liveness timeout` / `CASESession timed out` / resubscribe).
3. Mesh view: `curl -s http://192.168.11.121:8080/diagnostics` (strip `NetworkData` before saving).

Raw results: [measurements/2026-11-24/](measurements/2026-11-24/). Summary:

| Metric (wired, 60 pings/node) | Before (15:58Z, Apple TV only) | After (16:10Z, + MR5U) |
|---|---|---|
| Loss Living Room thermostat / Hall thermostat / Guest TRV | 0 / 0 / 0 % | 0 / 0 / 0 % |
| Loss Small Room TRV / Loft TRV | 1.7 / 1.7 % | 3.3 / 1.7 % |
| Loss Office TRV | **13.3 %** (avg 2.3 s, max 5.6 s) | 1.7 % (avg 1.4 s) |
| Avg RTT (all) | 1.35–2.31 s | 1.29–1.58 s |
| Mac (Wi-Fi, 30 pings) | 0 % loss all 6 | 0 % except Guest 3.3 % |
| Thread routers | 1 (Apple TV; star topology) | 2 (Apple TV + MR5U, LQ 3/3) |
| Border routers / LAN routes | 1 | 2 (ECMP) |
| matter-server 7-day | 35 unavailable, 263 liveness timeouts, 2200 CASE timeouts, 533 resubscribes | re-measure ≥ 2026-12-01 |

Read: the IP-level difference right after the join is within noise. The Office TRV improvement can't be pinned on
the MR5U, because every device was still parented by the Apple TV. Real gains come from the **redundancy** (2nd BR, 2nd
router) and from devices re-attaching to the MR5U if it is closer to them. Apple TV MAC counters at 16:09Z:
11054 unicast in, **572 in-discards**, 12 in-errors, 20 out-errors/discards. Re-run `/diagnostics` later and compare
them and the child tables.

**Follow-ups:** re-measure after ~1 week (2026-12-01): the 7-day log counts, which children moved to the MR5U.
> **Gotcha:** `curl http://192.168.11.121:8080/node/dataset/active` returns the Thread **network key and PSKc in clear**. Don't run it
> unfiltered into logs/transcripts; pipe through `jq '{Channel,PanId,ExtPanId}'`.
>
> Zigbee coordinator (radio 1) and OTBR (radio 2) are in the **same box on the same channel 25** since 2026-11-24. On 2026-11-26 the NCP
> counters showed CCA failures ≈ 0, so co-channel interference was not the cause of that day's Zigbee failures. Still worth separating.

Consider moving Thread or Zigbee off **channel 25**: both meshes share it today. That's a Zigbee/Apple change, not
done here.
