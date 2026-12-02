# Logbook — z2mqtt

Reverse-chronological. Newest entry on top. One entry per task that touches **z2mqtt** — what changed,
why, server commands run, verified outcome. See `../../LOGBOOK.md` for the project-wide log.

## 2026-12-01 — Loft Bedroom/Blinds Switch: up (right) button dead → module reset to single_rocker
User: blinds switch only works for down. Journal: last `right_press` 11-26 10:48; since 11-27 15:11 only `left_press`, and each press arrives as two
short pairs (rocker-mode edge reporting). Diagnosis: the module lost its `dual_push_button` mode (factory `single_rocker`), not caused by the
12-01 OTA. z2m's cached `device_mode` still read `dual_push_button`. `get device_mode` → `Delivery failed` (asleep). Started a set-retry loop on the box
(`tools/blinds-mode.sh`). The first version's success check (no error within 12 s) gave a false OK at 23:54:01; it now also requires z2m's state republish.
12-02: 132 `Delivery failed` (00:23–00:55, module never pressed), then from 00:56 no more errors: herdsman queued the writes for the next check-in.
Stopped the loop at 01:31. Pending: the next press should deliver the queued write; verify with a `right_press` in the journal.

## 2026-12-01 — OTA: 4 ZBMINIL2 to 4354, Hue blinds switch to 33576193
Babysat the pending OTAs one at a time from homelab-notebook (`sudo sh zq.sh bridge/request/device/ota_update/update '{"id":"<name>"}'`).
A batch of 5 started together at 2026-11-30 22:57 left 2 running and 3 failed (`Device didn't respond`, `ABORT`).
- Office/Lights + Little Room/Lights: 4110→4354, done 00:09 (4413 s / 4431 s, in parallel).
- Guest Room/Lights: 4110→4354, done 01:28 (4388 s, alone; running alone isn't faster).
- Entry Hall/Ligths: 4110→4354, done 03:03 (4404 s).
- Loft Bedroom/Blinds Switch (Hue switch module, battery): `update` → `Device didn't respond to OTA request` again at 03:26. Used
  `bridge/request/device/ota_update/schedule` instead (z2m log: `Scheduled OTA update … on next request from device`). It runs when the device next
  queries for an image. Pressing the switch wakes it.
  It started by itself at 04:54 (about 1.5 h later, no button press) and finished 05:15 (1207 s), 33569808→33576193. All 5 devices are now `idle` (up to date).

## 2026-11-30 — Entry Hall/Ligths (ZBMINIL2) re-paired via 10 wall-switch toggles
Orphaned again (commands `Delivery failed`, two OTA attempts got no response). The user's breaker cycle gave no rejoin. I opened permit_join via MQTT, and the user toggled the wall switch 10×:
it joined and configured at 23:07:23, then **left at 23:07:33** (the reset finished after the early rejoin). I reopened permit_join: it joined fresh, the interview and configure succeeded,
permit_join closed. `/get` answers: state OFF, LQI 120, fw 4110, update 4354 available ("reduce unexpected disconnections"). Seen at the same time: 3 concurrent OTA updates on other
ZBMINIL2s (`…100eda`, `…175f3c`, Guest Room/Lights aborted), each ~75 min.

## 2026-11-29 — Recovered after MR5U power-cycle
User power-cycled the MR5U; z2m resumed 20:38:29 on its own (systemd restart loop), devices joining, 0 delivery failures, 0 MQTT entities unavailable at 20:39.

## 2026-11-29 — Coordinator unreachable since 03:48 (investigation)
z2m crash-looping: `Failed to init port … EHOSTUNREACH 192.168.11.121:6638` → `HOST_FATAL_ERROR`, NRestarts 2311. MR5U absent from LAN (see root
LOGBOOK). Fix = power-cycle the MR5U; z2m reconnects by itself (systemd keeps restarting it). Afterwards watch for the frame-counter rollback (README).

## 2026-11-27 — Entry Hall/Ligths still dead after the IEEE restore (investigation)
08:05: nothing received from `0x44e2f8fffe22af6c` since 11-24 16:47: no reports, no `Accepting joining`. Every `set` fails `Delivery failed for '50001'`.
Before the migration it rejoined by itself every 1–2 days (`Accepting joining` 11-10…11-23, LQI 92–152). It has been unstable since the Hall/Thermostat router was removed 11-10.
Since 11-24 it has made no join attempts at all, so it isn't hearing any router or the coordinator. That's not fixable from software: power-cycle it at the breaker. If still
no join, factory-reset it (long-press 5 s) with permit_join on. If it keeps dropping, it needs a mains router (smart plug) near the hall.

## 2026-11-27 — Restored old coordinator IEEE on the MR5U → silent sensors and dead commands fixed
Symptoms: Kitchen, Living Room, Dining Room, Guest Bathroom, Loft Bathroom and Loft Bedroom SNZB-02P silent since 11-24 16:2x (Kitchen since
11-25 23:17). Kitchen/Switch and Entry Hall commands failed with `Delivery failed`. Broadcast-failure storm in the log. The 11-26 session's `cleanup-old-coordinator-binds.js` extension (its notes were only on branch `claude/sharp-gates-6u1p42`, merged to main 11-27)
had fixed only devices parented by the coordinator, so 11 devices were still stale.
Cause: binds + stored TC address = old IEEE `0x8c8b48fffe9583ba`, so devices broadcast NWK_addr_req forever. Fix: snapshot
`/var/lib/zigbee2mqtt.bak-pre-eui64-20261127`. Wrote NVM3 `STACK_RESTORED_EUI64` = old IEEE (`tools/set-eui64.js`, token was blank, status 0),
removed the extensions, restarted z2m 00:27:56 → `Coordinator address changed, updating to '0x8c8b48fffe9583ba'`, resumed. Verified: by 00:34,
17/19 devices were heard after the restart, all 6 silent sensors included. Kitchen/Switch and Garden/Water answer `/get`. Then `device/configure` on the 8 devices that
had been re-bound to `0xfc11…` (5 mains OK, 3 sleepy errors) and loaded the cleanup extension with OLD/NEW swapped: 6/8 `0xfc11` binds removed.
**Open:** Little Room/Air Sensor + Loft Bedroom/Switch stale binds (extension retries; Candeo answers NOT_PERMITTED). Remove the extension when it logs
`all clean`. Entry Hall/Ligths has been unreachable since 11-24 16:47 and **needs a breaker power-cycle**. Blinds Switch is sleepy (press to verify).
**SLZB-06M must now be erased before any reuse (same IEEE).**
## 2026-11-26 — Switches not responding: stale old-coordinator binds removed (in progress)
User: kitchen, hall and loft bedroom switches misbehave. Found: 13× Kitchen/Switch + 12× Entry Hall set failures today (`Delivery failed`), 1 Loft
Bedroom/Switch brightness failure; `BROADCAST failed '65533'` ramping from 11-25 23:00 (~280/h overnight); NCP counters: APS unicast 34 ok / 775 failed,
CCA fails ≈ 0, MR5U uptime 44 h (no reboot → not a frame-counter rollback). `database.db`: **every** device still bound to the old IEEE
(configure never unbinds). Backed up `database.db.bak-pre-unbind-20261126`, installed external extension `cleanup-old-coordinator-binds.js`
(see README). Removed at once: Living Room/Lights, Office/Lights, Little Room/Lights, Guest Room/Lights, Loft Bedroom/Switch (all 4 clusters).
After that both routers answer `/get`. Broadcast failures had already fallen to ~0 from 12:40. Still stale (14, sleepy or unreachable): Kitchen/Switch,
Entry Hall/Ligths, Loft bedroom button, Garden/Water, Loft Bedroom/Blinds Switch, 9 air sensors; they clean up as they wake. Network map: Kitchen/Switch
child of Living Room/Lights, downlink fails (one-way); Entry Hall has no parent. Both need a breaker power-cycle on site.

## 2026-11-24 — Re-bind status at 18:56 (open)
Retry loops 17:56–18:56 re-bound Office + Little Room air sensors (7/19 total on the new IEEE). **Still bound to the old IEEE, so not reporting:**
Kitchen/Switch, Entry Hall/Ligths, Garden/Water, Loft Bedroom/Blinds Switch, Loft bedroom button, Kitchen, Living Room, Dining Room, Guest Bathroom,
Guest Bedroom, Loft Bathroom and Loft Bedroom air sensors. Needs: press each device's button (Entry Hall: breaker) while `device/configure` is retried.

## 2026-11-24 — Sensors silent: bindings still on old coordinator IEEE → reconfigure
9 air sensors, button, blinds switch, Entry Hall silent since 16:54 (normally 4–14 reports/26 min). `database.db`: all binds →
`0x8c8b48fffe9583ba` (old IEEE). `device/configure` for all 19: OK for Living Room/Lights, Loft Bedroom/Switch, Office/Lights, Little Room/Lights,
Guest Room/Lights; 14 sleepy/unreachable failed (`Delivery failed`). Started a 45-min retry loop; the user was asked to press each sensor's button.

## 2026-11-24 — SLZB-06M unplugged
User unplugged the old coordinator (radio not reset; kept as rollback). Verified offline from the Mac (`nc -z 192.168.11.228 80` fails).

## 2026-11-24 — MR5U moved to PoE → frame-counter rollback, fixed
Graceful move (z2m stopped, MR5U Thread disabled, then re-enabled → z2m "started (resumed)"). After it, both routers (`Living Room/Lights` nwk 10001,
`Loft Bedroom/Switch` 52280) and `Entry Hall/Ligths` failed every `/get` with `Delivery failed`. Same physical spot; disabling MR5U Thread didn't help.
Forced backup showed NWK frame counter 24 191 396 < 24 191 859 from before the reboot. Ran repeated `/get`s to 6 mains devices (29 rounds, ~2 min):
both routers answered from 17:07. Network map 17:08: 17/19 devices in neighbour tables; not yet seen: Dining Room + Guest Bedroom air sensors,
Entry Hall/Ligths (historically needs a breaker power-cycle).

## 2026-11-24 — Coordinator migrated SLZB-06M → SLZB-MR5U radio 1 (backup restore)
`systemctl stop zigbee2mqtt` (wrote fresh coordinator_backup.json 16:32), snapshot `/var/lib/zigbee2mqtt.bak-pre-mr5u-20261124`. SLZB-06M radio put
in Zigbee Flash Mode (bootloader; verified `Gecko Bootloader v1.A.3` on :6638). `serial.port` → `tcp://192.168.11.121:6638`, deployed. z2m:
"Forming from backup" → "New network formed!" → "started (restored)", 20 devices. **Coordinator IEEE changed** 0x8c8b48fffe9583ba →
0xfc1119fffeaa036b (MR5U EUI64 not rewritable). Verified: both routers answer `/get`; within ~15 min 15 of 19 devices sent live reports
(sensors, switches, blinds, button); 5 sleepy devices pending at commit time. A failed sed edit + rebuild restarted z2m against the
bootloader for a few seconds (no harm). User told to unplug the SLZB-06M and keep it un-reset for rollback.

## 2026-11-24 — Investigation: coordinator migration to SLZB-MR5U (planning only)
Read-only. z2m 2.14.2 / herdsman 10.10.0 / EmberZNet 8.0.2, coordinator IEEE 0x8c8b48fffe9583ba, 19 devices. Target: MR5U radio 1 EFR32MG24 ember fw 20250212. Migration plan proposed (backup → stop z2m → old adapter off → repoint serial.port → restore on start); nothing changed. SSH was blocked by 1Password, data read from the z2m frontend.

## 2026-11-10 — Rejoined TRVs blocked; Entry Hall switch lost its parent
3 force-removed AVATTO TRVs (batteries still in) rejoined 07:10–19:23 as `0xa4c…`. Removed again with `block: true`;
blocklist also added to the Nix z2m settings (the module regenerates configuration.yaml) and deployed, verified present after
restart. `Entry Hall/Ligths` (ZBMINIL2, end device) last seen 17:24, `Delivery failed` at 20:49. The mesh is down to 2 routers after
the Shelly/Bosch removal (both physically gone since 11-09). Needs a power-cycle on site.

## 2026-11-10 — Removed the 6 heating devices replaced by tado° X
Via MQTT `bridge/request/device/remove` (force) as the zigbee2mqtt user: Little Room, Guest Bedroom and Loft Bedroom TRV
Valves, Hall/Thermostat, Dining Room/Thermostat → all `ok`. Office/TRV Valve "does not exist" (had already left the network),
so its 19 retained discovery topics were cleared by hand and its devices.yaml entry deleted (z2m stopped/started). Backups
`database.db`/`devices.yaml` `.bak-pre-tado-20261110`. z2m active, no errors after restart.

## 2026-11-10 — Identified heating devices replaced by tado° X
Read-only. 4 AVATTO TRVs still online; Shelly `Hall/Thermostat` last seen 11-09 17:47, Bosch `Dining Room/Thermostat` last
seen 11-09 15:00. HA's Ground Floor calibrator makes z2m log a failed publish to the Bosch every 5 min. No change made.

## 2026-10-30 — HA migration Phase 2
Moved to homelab-notebook (NixOS). casaos container removed 21:53:30; data split into devices/groups/secret.yaml; network resumed on the laptop at ~21:56 with all 26 devices. pan_id/ext_pan_id must be literals (no `!secret` support). UI proxy (nginxIntern host 21) repointed.

## 2026-10-30 — HA migration Phase 1 (mosquitto → homelab-notebook)
compose: `extra_hosts: mosquitto:192.168.11.21`, recreated 21:33:48. Reconnected to the laptop broker within ~10 s; `bridge/state` online, health_check healthy.

## 2026-09-22 — Restarted to republish HA discovery
Broker had 0 `homeassistant/#` configs after a mosquitto restart; z2m healthy but didn't republish
(ignored manual `homeassistant/status online`). `docker restart z2mqtt` ×2 (once more after mosquitto
persistence change) → 253 configs. Noted file log stalled at 20:04 while MQTT kept flowing.

## 2026-06-09 — Hello World
Logbook initiated alongside `README.md`. Documented from live server state; no change made to the running service.
