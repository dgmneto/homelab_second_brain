# Logbook — tailscale

Reverse-chronological. Newest entry on top. One entry per task that touches **tailscale** — what changed,
why, server commands run, verified outcome. See `../../LOGBOOK.md` for the project-wide log.

## 2026-11-29 — Root cause: Tailscale global nameserver missing (no Pi-hole off home Wi-Fi)
Proved Pi-hole itself is correct: of 330 domains the iPhone resolved via Pi-hole since 10:15, 0 are on HaGeZi
Pro (230,523 `||domain^` entries checked, parent-domain matching). Home blocking 40–47%/h (19–20h).
Bug: `tailscale dns status` (cloud node) → "no resolvers configured" — tailnet has no global nameserver, so
with Tailscale on and off home Wi-Fi the phone uses carrier DNS. Pi-hole saw the iPhone's tailnet IP only
10-28→10-30 and 11-28 23:33–23:55; today 12–19h (away) ~9 queries/h total. Proton VPN "fixes" it because
iOS runs one VPN at a time and Proton's NetShield blocks. Fix is in the admin console (user): DNS → global
nameserver `100.67.47.127` (+ `94.140.14.14` fallback) + Override DNS servers. READMEs updated.

## 2026-10-28 — Verified cloud-session access to both servers
From a cloud session: `ssh casaos` → claude, `sudo -n whoami` = root; `ssh homelab-notebook` → claude,
`sudo -n whoami` = root, NixOS 26.05.20261007.2efa67f. First notebook attempt failed (publickey) because
this session's `~/.ssh/config` predated the hook update in 7b2df0b — re-ran the hook; noted in tailscale README.

## 2026-10-28 — homelab-notebook joined (tag:server, Tailscale SSH)
NixOS `services.tailscale` + `extraSetFlags`, joined with `Laptop Server Auth Key` piped over stdin →
`homelab-notebook` 100.67.47.127, no routes. Cloud hook's `homelab-notebook` ssh entry switched from
`dgmneto@192.168.11.21` (needs a key cloud sessions lack) to Tailscale SSH as `claude`. Gotchas
(RemoveIPC wipes /dev/shm, empty key ⇒ interactive login hang) in README.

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

## 2026-10-28 — Installed on casaos as tagged subnet router
Native apt install (1.104.4) from pkgs.tailscale.com bookworm repo; persisted `net.ipv4.ip_forward=1`
(IPv6 forwarding left off on purpose — would kill SLAAC). Joined with one-off key
`op://Personal/Tailscale/CasaOs Auth Key` staged in `/dev/shm` and shredded by trap; flags
`--hostname=casaos --advertise-tags=tag:server --advertise-routes=192.168.11.0/24,192.168.14.0/24,192.168.15.0/24
--ssh --accept-dns=false --accept-routes=false --operator=dgmneto`. User added tagOwners/autoApprovers/ssh
rules to the tailnet policy. Verified: node `100.79.139.39` online, `tag:server`, KeyExpiry null;
`.11` + `.14` routes primary (auto-approved); `.15` advertised but pending manual approval (not in
autoApprovers); resolv.conf unchanged (192.168.11.1); 23/23 containers up, same set as pre-install
snapshot; host IPv6 RA routes intact; overseerr.intern still 307 from LAN. Not yet verified: end-to-end
from an off-LAN tailnet device.
