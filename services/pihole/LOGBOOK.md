# Logbook — pihole

Reverse-chronological. Newest entry on top.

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

## 2026-10-28 — Installed on homelab-notebook
New `nixos/pihole.nix` (pihole-ftl + pihole-web, StevenBlack list, upstreams 1.1.1.1/1.0.0.1/9.9.9.9,
DNSSEC, listeningMode ALL, port 80, weekly `pihole-gravity.timer`), imported in `flake.nix`. UI password
in root-only `/etc/pihole-secrets.env` via EnvironmentFile. Deployed (two switches). Verified from casaos
over tailnet and LAN: `doubleclick.net` → `0.0.0.0`, `example.com` resolves, `pi.hole` → node IP;
`/api/auth` with a wrong password → "password incorrect"; gravity 76148 domains; timer next Sun 04:17.
Not done (needs the user): Tailscale admin console DNS settings, moving the UI password into 1Password.
