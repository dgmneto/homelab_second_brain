# Logbook — homeassistant

Reverse-chronological. Newest entry on top. One entry per task that touches **homeassistant** — what changed,
why, server commands run, verified outcome. See `../../LOGBOOK.md` for the project-wide log.

## 2026-12-02 — SimpliSafe: Python deps added, config flow left to the user
Request: add the built-in `simplisafe` integration. Nix HA can't pip-install, so `"simplisafe"` went into `extraComponents`
in `hosts/homelab-notebook/nixos/home-automation.nix` (box backup `home-automation.nix.bak-pre-simplisafe-20261202`) and was deployed
(host LOGBOOK). Verified: HA restarted 10:10:53 GMT, `/` answers 200, and the running HA's PYTHONPATH (`/proc/<pid>/environ`) holds
`python3.14-simplisafe-python-2026.09.0`. No simplisafe config entry existed before. **Not done:** the config entry itself.
The flow is OAuth: HA shows a SimpliSafe login link; after login the browser lands on a `com.simplisafe.mobile://…?code=…` URL
that it can't open, and that code is pasted back into HA. That needs the user's SimpliSafe login, so the user does it.
Gotcha found on the way: `sudo <HA's /proc/<pid>/exe> -c 'import simplipy'` fails with ModuleNotFoundError even when the lib is
installed. That's the bare python3.14; the deps come from the `.hass-wrapped` wrapper's PYTHONPATH. Check `/proc/<pid>/environ` instead.

## 2026-11-30 — Office TRV: stale node 9 removed, dashboard repointed to node 11
The user factory-reset and re-paired the Office TRV with every controller; it is HA **node 11** (Thread host `16CDB531E0C282AC`). HA put node 11 on the same device as node 9
(the serial matched). With HA stopped: matter-server ws `remove_node` 9 (removed; RemoveFabric failed as expected, since the device was reset). Then deleted node 9's 8 entities and its
identifier from `.storage` (backups `*.bak-pre-node9-20261130`), and changed the dashboard's `climate.smart_radiator_thermostat_x_2` (2 refs) → `climate.office_office_trv`.
Verified: the device has only the node 11 entities; no dashboard reference is missing; `climate.office_office_trv` = heat. A sweep with the Apple TV's exit node off: 6/6 at 0 % via the Apple TV and the laptop BR.

## 2026-11-30 — otbr integration → laptop OTBR
`.storage/core.config_entries` otbr `url` `http://192.168.11.121:8080` → `http://127.0.0.1:8081` (HA stopped; backup `.bak-pre-otbr-20261130`). No otbr errors after the restart.

## 2026-11-30 — `core.network` adapters → `lan0`
New USB NIC on homelab-notebook. With HA stopped, `configured_adapters` `["enp2s0"]` → `["lan0"]`, then the box rebooted. No matter errors after boot; ha.intern → 200.

## 2026-11-29 — Zigbee + tado entities available again
After the MR5U power-cycle + matter-server restart: unavailable count went 171 → 0 for mqtt, 38 → 2 (TRV humidity) for matter. HA not restarted.

## 2026-11-29 — "Everything unavailable" triage
Investigation. 171 entities unavailable since 03:48–03:53 (130 mqtt, 38 matter): MR5U coordinator/Thread BR offline (root LOGBOOK). HA itself fine.
Per-integration count: join `unavailable.sql` output with `.storage/core.entity_registry` platform (README).

## 2026-11-26 — tapo_control pytapo 3.4.32; smlight (SLZB-06M) entry removed
HACS had updated tapo_control to 7.2.15 (pins pytapo==3.4.32): DependencyError at boot. Bumped the Nix override (version + hash from PyPI's sdist
sha256), deployed 13:09. Verified: no pytapo/DependencyError after restart, 128/154 pet-camera states non-unavailable in the 2 min after boot.
Removed the `smlight` config entry for the retired SLZB-06M (192.168.11.228) + its device + 22 entities offline (HA stopped; backups
`core.{config_entries,device_registry,entity_registry}.bak-pre-smlight-rm-20261126`); not referenced by dashboards/YAML. No smlight errors after start.
Note: the device registry now uses `config_entry_id` (singular) + `primary_config_entry`, not a `config_entries` list.

## 2026-11-26 — Bike charger status sensor + arrival notification
Appended `input_boolean:` + `template:` blocks to configuration.yaml and one automation to automations.yaml (backups
`*.bak-pre-bike-notify-20261126`; source `services/shelly/ha/`). `check_config` can't run on the box (wants to pip-install colorlog),
so validated by restart + log. Two restarts, both clean for the new config. Unrelated errors seen at boot: **tapo_control now wants pytapo
3.4.32** (Nix has 3.4.31, so the camera is down again; bump the override) and smlight still polls the retired SLZB-06M `192.168.11.228`
(delete that config entry).

## 2026-11-26 — Bike Charger button moved into the Hall card
User asked for it in the Hall card. With HA stopped (backup `lovelace.lovelace.bak-pre-hall-sub-20261126`): removed the standalone
card, added a `switch.bike_charger` sub-button (tap → more-info) to the Hall bubble-card. HA active. Not checked in a browser.

## 2026-11-26 — Shelly integration + Bike Charger dashboard button
`shelly` added to extraComponents (deployed). With HA stopped: appended the shelly config entry to `.storage/core.config_entries`
(backup `.bak-pre-shelly-20261126`); then appended a Bubble-Card button (entity `switch.bike_charger`, tap → more-info,
power sub-button) to Home → Ground Floor in `.storage/lovelace.lovelace` (backup `.bak-pre-bike-charger-20261126`). 18 entities
created; HA active, no shelly/lovelace errors. Not checked in a browser. (A first add attempt failed on a script bug while HA was
stopped; HA was restarted untouched and the add retried.)

## 2026-11-15 — Unavailable entities triage
Investigation. Listed unavailable entities from the recorder DB (new `tools/unavailable.sql`). Groups: all tado° X
Matter climate entities since 2026-11-14 19:04 (Thread routing loop, see matter LOGBOOK); Sonos `media_player.living_room`
+ settings, Octopus cost sensors, iPhone sensors since 11-10 21:04; UniFi Protect router/front_garden entities since
11-13 06:49; living-room pet camera controls since 11-13 22:26. Only the Matter group was diagnosed.

## 2026-11-10 — tapo_control fixed via Nix-supplied deps
Added `onvif`/`ffmpeg`/`stream` to extraComponents, plus `python-kasa` and pytapo overridden to 3.4.30 (from PyPI sdist) in
extraPackages. Deployed 21:04. HA: no "Setup failed"; Living Room Pet Camera back (68/77 entities with state, camera
`idle`). The "Invalid config: onvif, tapo_control" notice should no longer appear.

## 2026-11-10 — octopus_energy handed to HACS
The HACS update failed with Errno 13 because octopus_energy was a Nix-store symlink (read-only). Removed it from Nix
customComponents and added pydantic to extraPackages (deployed). Installed a writable copy of 19.2.1, restarted HA. The
user updates to 19.3.0 from HACS.

## 2026-11-10 — "Invalid config: onvif, tapo_control" notification explained
Read-only. tapo_control 7.2.13 was re-downloaded via HACS on 11-09 15:24; since the next boot (15:32) setup fails because
`onvif` can't import (no onvif-zeep-async in the Nix build). Shows after every restart; unrelated to the tado work. README updated.

## 2026-11-10 — HomeKit Bridge: stop exporting climate (tado duplicates)
User saw every tado TRV/thermostat twice in Apple Home: once native (Matter), once via HASS Bridge, which included the
whole `climate` domain. The only climate entities are the 6 tado ones. With HA stopped: removed `climate` from the homekit
entry's `options.filter.include_domains` (now cover, light; backup `core.config_entries.bak-pre-homekit-climate-20261110`),
then restarted HA.

## 2026-11-10 — Heating automations removed, dashboard switched to tado° X
User: tado runs heating now. With HA stopped (backups `*.bak-pre-tado-cleanup-20261110`): removed 8 automations from
automations.yaml + registry (Ground Floor, Guest Bedroom, Office, Little Room and Loft offset/calibrator automations,
Enable Thermostat); deleted config entries `zoned_heating` and the template "Number of TRV valves demanding heat"; purged
the orphan Hall/Thermostat device + its select entity. Lovelace: old TRV/thermostat entities → the 6 tado climate entities,
and icon JS now derives heating/idle (no hvac_action over Matter). HA restarted. Verified: no old entities, devices or
dashboard refs; 6 automations left; all tado climates reporting; no new errors (only the known onvif/tapo ones).
Not checked in a browser.

## 2026-11-10 — Stale heating automations after tado° X install
Read-only. 8 automations + 1 template still target the replaced Zigbee TRVs/thermostats (list in
../matter/README.md). Ground Floor calibrator fails every 5 min against the vanished Bosch thermostat. Nothing changed.

## 2026-11-09 — Ground Floor thermostat dashboard icon not showing
The "Ground Floor" bubble-card separator's sub-button (`climate.living_room_living_room_thermostat`, Matter tado X) picked its
icon from `attributes.hvac_action`, which this entity never reports (recorder: only current_temperature/temperature/
friendly_name) → `setAttribute("icon", undefined)` → blank. Stopped HA, backed up `.storage/lovelace.lovelace` →
`lovelace.lovelace.bak-pre-icon-20261109`, rewrote the styles JS to fall back to state/temperature-derived action and added a
static `icon: mdi:radiator` + `show_icon: true` on the sub-button, started HA. Verified: service active, `/` 200, no errors,
new config on disk. Not visually verified (no browser/token from the cloud session) — clients may need a frontend reload.

## 2026-11-01 — Leftover fixes
better_thermostat removed from HACS; dead YAML http block removed; Repairs cleared; ground-floor automation repointed and kept
off. tapo_control analysed (one C225 camera, version pin mismatch with Nix pytapo), left for the user's decision.

## 2026-11-01 — Dead entities removed
webOS TV integration deleted; 13 unavailable mobile_app sensors deleted; 2 UniFi Front Garden camera entities disabled. Offline
`.storage` edit (backups `*.bak-pre-dead-cleanup-20261101`), HA down 14 s, verified nothing came back. Method added to README.

## 2026-10-31 — Post-migration sweep
Healthy vs baseline. Leftovers recorded in README (better_thermostat/tapo_control code missing, dead off automation, dead YAML http
block, stale HACS repairs). No changes made.

## 2026-10-31 — Bubble-Card JS restored (dashboard "Configuration error")
`/hacsfiles/Bubble-Card/bubble-card.js` was 404 (folder lost ~2026-09-22, like tapo_control/octopus_energy). Restored HACS's recorded
v3.1.6 from the upstream tag's `dist/` into `www/community/Bubble-Card/`. 200 locally + via proxy. Clients need a reload.

## 2026-10-31 — HA migration Phase 4 (Home Assistant → homelab-notebook)
Moved to homelab-notebook (NixOS, 2026.10.4). Downtime 10:22:20–10:26:33. Gotchas: `.storage/http` holds trusted_proxies (YAML ignored), so I added 192.168.11.13/32; `core.network` configured_adapters eth1 → enp2s0; discovery flows needed samsungtv/homekit_controller in extraComponents. Verified against the pre-move unavailable baseline. casaos container removed; config dir kept. tapo_control still needs the HACS redownload.

## 2026-10-30 — HA migration Phase 3
Matter config entry url → `ws://192.168.11.21:5580/ws` (jq edit of `.storage/core.config_entries` with the container stopped; backup `.bak-pre-matter-move`). Plain stop/start: down ~22:23:51–22:25. Connected to the laptop matter-server + mosquitto; no errors.

## 2026-10-30 — HA migration Phase 1 (mosquitto → homelab-notebook)
compose: `extra_hosts: mosquitto:192.168.11.21`, recreated 21:34. Down until 21:37:50 (LSIO "fixing python package permissions" pass on new containers), then connected to the laptop broker; no MQTT errors in the log.

## 2026-10-30 — Migration to homelab-notebook: Phase 0
See `MIGRATION.md`. Inventoried config entries (29 domains), custom components (hacs, espsomfy_rts,
zoned_heating on disk; **octopus_energy and tapo_control have entries but no code**), trusted_proxies
(needs nginxProd 192.168.14.33 added before moving), HomeKit bridge port 21064. Off-host copy of the
2026-10-30 automatic backup at `homelab-notebook:/var/backups/ha-migration/`. No change to the running HA.

## 2026-09-22 — "All devices missing": MQTT entities unavailable; tapo_control missing
188/188 mqtt entities unavailable (discovery wiped by mosquitto restart) → fixed via z2m restart +
mosquitto persistence; 21:13 restore_state dump shows 0 mqtt unavailable. Separately, HACS
`tapo_control` folder is gone from custom_components (since ~08-10); needs HACS redownload (user).

## 2026-09-22 — Investigation: reported down, found up
Container up 2d; 200 on `192.168.14.73:8123` and `https://ha.intern.dgmneto.com` from the LAN.
`external_url` = `ha.intern` (LAN-only; resolves publicly to a private IP), so HA cannot be reached
off-LAN. Logs: DNS timeouts to 192.168.11.1 ~01:00 09-22 (unifiprotect disconnect), otherwise quiet.

## 2026-06-09 — Hello World
Logbook initiated alongside `README.md`. Documented from live server state; no change made to the running service.
