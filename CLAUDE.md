# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read this first — this repo is built for agents to improve

This is a **second brain** for the homelab, optimized for the agents that read it. **You are not just a
consumer of these notes — you are their maintainer.** Every agent that runs here must actively leave the
repo better for the next iteration than it found it.

Operating rules for every task:
- **Fix the repo the moment reality contradicts it.** If you acted on a note/README/ACCESS/runbook and
  it was wrong, stale, or misleading, **correct it in the same task** — don't just work around it. The
  bug is the documentation, not just the situation.
- **Capture every mistaken assumption you had to recover from.** If you wasted a step on a wrong guess
  (wrong path, wrong hostname, wrong auth, a tool that overflowed, a command that doesn't exist here),
  write the correction down where the *next* agent will hit it first, so they never make that guess.
  The qBittorrent runbook (`read_page` overflows → use a screenshot; all-stopped-at-0B = watchtower
  restart) is the model: record the gotcha AND the shortcut.
- **Move/rename/restructure freely** when the current layout caused the confusion. Put facts where an
  agent would look for them, add cross-links, split or merge files. Don't preserve a bad structure out
  of caution — improving navigability is part of the job.
- **Prefer durable fixes over notes.** If something keeps biting (e.g. a literal that should be an
  `op://` reference, a missing permission, an unpinned image), fix the root cause and document that you
  did, rather than leaving a "watch out for this" forever.
- **Leave breadcrumbs as you go**, not just at the end: a new quirk, a verified command, a corrected
  IP/port — append it to the right README/ACCESS/LOGBOOK immediately, then commit + push (see below).

Treat anything in here as provisional: if a recalled fact, file, flag, or hostname doesn't match what
the server actually shows, trust the server and update the repo.

## What this repo is

It is **not** the deployment. There is no application code to build, lint, or test here.
Durable cross-cutting facts (the "project memory") live in [notes/](notes/); per-machine knowledge in
`hosts/<host>/`; per-service knowledge in `services/<svc>/`. This repo is the single source of truth — keep memory here, not in scratch stores.

The casaos deployment (docker-compose stacks) lives **on that server** at `/home/dgmneto/homelab`,
version-controlled separately at `git@github.com:dgmneto/homelab.git` — to change a casaos service you
edit compose files on the server, not in this repo. Exception: homelab-notebook's NixOS config *is* in
this repo (`hosts/homelab-notebook/nixos/`) and is deployed from here.

Knowledge has two axes:
- **`hosts/<hostname>/`** — one per machine: hardware, OS, SSH access, storage, deploy method,
  host-level cron/timers, host LOGBOOK. Index: [hosts/README.md](hosts/README.md).
- **`services/<service>/`** — one per service, flat regardless of host; each README says where it runs.
  Service → host map: [services/README.md](services/README.md).
- **`notes/`** — cross-cutting memories (this folder *is* the harness auto-memory symlink; don't move it).

Rule of thumb: "is it about the box or about the app?" Disk/OS/SSH/cron → `hosts/`; ports/config/
quirks of one app → `services/`.

## Hosts — read the host README before touching a box

| Host | IP | Runtime | SSH | Read |
|---|---|---|---|---|
| `casaos` (alias `homelab`) | `192.168.11.13` | x86_64 Debian 12, docker compose | `ssh dgmneto@homelab` | [hosts/casaos/README.md](hosts/casaos/README.md) |
| `homelab-notebook` | `192.168.11.21` | NixOS 26.05, native modules | `ssh homelab-notebook` | [hosts/homelab-notebook/README.md](hosts/homelab-notebook/README.md) |

Top gotchas (detail in the host READMEs):
- **casaos' compose repo (`/home/dgmneto/homelab`) is NOT backed up automatically** (the broken Sunday `backup.sh`
  cron was deleted 2026-11-01). casaos has no working GitHub key: commit on the box (as dgmneto) and **push from the Mac**, or from a cloud session via `add_repo` + a git bundle (recipe in the casaos README, "Deployment architecture").
- **casaos** is x86_64, not a Raspberry Pi. If the 1Password SSH agent is locked, bypass it:
  `ssh -o IdentityAgent=none -o IdentitiesOnly=yes -i ~/.ssh/id_rsa dgmneto@homelab`. Use `dgmneto`
  (sudo needs the user's password), not `openclaw`. A service "down" is usually a **full disk** —
  `df -h /footage /library` first. Both volumes are on an LVM RAID1 mirror; read
  [notes/disk-health-storage-array.md](notes/disk-health-storage-array.md) before touching storage.
- **casaos** runs Tailscale natively (node `casaos`, subnet router for .11/.14/.15, Tailscale SSH) —
  remote access path when off-LAN; see [services/tailscale](services/tailscale/README.md). Claude **cloud** sessions join automatically via the SessionStart hook `.claude/hooks/session-start.sh` (uses the injected `TS_AUTHKEY`) and can then `ssh casaos` as user `claude` (Tailscale SSH, no key, passwordless sudo; details in that README).
- **Home automation (Home Assistant, zigbee2mqtt, mosquitto, matter-server) runs on homelab-notebook**, not casaos,
  since 2026-10-30/31 (NixOS modules in `hosts/homelab-notebook/nixos/home-automation.nix`); see
  [services/homeassistant/MIGRATION.md](services/homeassistant/MIGRATION.md). HA's `http:` settings are in `.storage/http`, not YAML.
  **Not Docker** any more — HA/matter-server are native services. Thread has **two border routers** since 2026-11-24: the **Apple TV**
  `192.168.11.236` (leader) and the **SLZB-MR5U** `192.168.11.121` radio 2 (OTBR, REST `:8080`); see [services/thread](services/thread/README.md). Its radio 1 is the **Zigbee coordinator** since 2026-11-24 (`tcp://192.168.11.121:6638`), running with the **old SLZB-06M IEEE `0x8c8b48fffe9583ba`** since 2026-11-27. That is why devices work again; see [services/z2mqtt](services/z2mqtt/README.md). **Erase the unplugged SLZB-06M before reusing it** (IEEE clone).
- **casaos** `qbittorrent` lives in `gluetunProtonVPN`'s network namespace — recreating gluetun takes it down.
  (`prowlarr` was moved **off** the VPN onto `internalNetwork` on 2026-06-22; verified running that way 2026-11-01.) watchtower updates everything weekly (Sun 10:00); autoheal is a no-op.
- **UniFi (UDR `192.168.11.1`)**: cloud sessions have `UNIFI_API_KEY` (Site Manager key). The local API is blocked by
  the agent proxy (private IP) — go through the cloud connector with `services/unifi/tools/unifi.sh <path>` (redacts
  secrets; `rest/setting` returns the device SSH password in clear). See [services/unifi](services/unifi/README.md).
- **homelab-notebook**: key exists only in 1Password — if it's locked you are locked out (no fallback),
  and the Bash sandbox can't reach the agent socket (disable sandbox for ssh/op). Its NixOS flake is
  **in this repo** at `hosts/homelab-notebook/nixos/`; `git diff` before every deploy. LAN NIC is a **USB dongle named `lan0`** since 2026-11-30 (`enp2s0` is dead/unplugged; the router reservation is bound to MAC — see host README). Hermes on it
  pushes to this repo, so `git pull --rebase` before editing. On the tailnet too
  (`homelab-notebook`, `tag:server`, Tailscale SSH): cloud sessions reach it as `claude` (passwordless
  sudo) without the 1Password key.
- **T3 Code server** on homelab-notebook (`t3code.service`, user `t3code`, tailnet `:3773`, Claude Code + Codex on the owner's subscriptions; provider ids `claudeAgent` / `codex`; Codex is upstream's static binary, not nixpkgs). **T3's agents have passwordless sudo and may edit/deploy `~dgmneto/nixos` themselves** (can't push here), so diff box vs repo before any deploy. Pair clients with `sudo -u t3code -i t3 pair`; see [services/t3code](services/t3code/README.md).
- **Need a real browser (sites that block bots)?** homelab-notebook runs a headed Google Chrome for agents, CDP
  `127.0.0.1:9333`, noVNC `127.0.0.1:6081` (SSH tunnel) or from the owner's phone at `http://homelab-notebook.tailaec82a.ts.net:6080/vnc.html` (Tailscale-identity gated); see [services/browser](services/browser/README.md).

## Accessing service web UIs (Claude-in-Chrome)

Every service with a web UI is reachable through the **Claude in Chrome** browser extension by driving
the user's local Chrome — the same Chrome that sits on/behind the home network, so it resolves the
nginx-proxy-manager hostnames that are not exposed to the public internet.

- **Internal hostnames (via `nginxIntern`):** `https://<service>.intern.dgmneto.com`
  (verified: `overseerr.intern.dgmneto.com`, also `qbittorrent.intern.dgmneto.com`,
  `prowlarr.intern.dgmneto.com`). qBittorrent proxies into the gluetun namespace (`gluetun:9090`); prowlarr goes straight to `prowlarr:9696`.
- **Public hostnames (via `nginxProd`):** e.g. Plex at `https://filmin.3e.dgmneto.com`.

Full authoritative URL list + which credential governs each UI is in `ACCESS.md` (pulled from the NPM
databases). The `Homelab` vault *does* hold some app-UI logins (qbittorrent, Prowlarr, Sonarr, Radarr,
Plex, nginx, NGINX Prod) — check `op item list --vault Homelab` before assuming none; see `ACCESS.md`.

How: `list_connected_browsers` → `switch_browser` (user clicks Connect in the right Chrome) →
`tabs_context_mcp` (create a tab) → `navigate` to the hostname → `read_page`/screenshot/`computer` to
drive it. Reaching `*.intern.dgmneto.com` requires the user's Chrome to be on the LAN (or via their
Tailscale — see [services/tailscale](services/tailscale/README.md)). The names resolve publicly (to
private `192.168.14.34`), so off-network they resolve but are unreachable without Tailscale. Do not type secrets into login forms —
pull from 1Password and have the user authenticate.

## Secrets — 1Password (`op` CLI)

Homelab secrets live in 1Password. The `op` CLI (v2.30+) is installed on the Mac and authenticated via
**desktop-app integration** — no manual `op signin` needed as long as the 1Password app is unlocked
(same app whose SSH agent signs GitHub pushes). Account: `dgmneto@gmail.com` / `my.1password.com`.

Vaults: **`Homelab`** (server/service secrets) and `Personal`. Find and read:
```
op vault list
op item list --vault Homelab                      # titles + categories
op item list --vault Homelab --format json | jq    # scriptable
op item get "<title>" --vault Homelab              # full item
op read "op://Homelab/<title>/password"            # one field, by secret reference
```
Known `Homelab` items (2026-10-28): `Plex - Claim`, `Cloudflare - DDNS`, `ProtonVPN - Gluetun`,
`Service Account Auth Token: Homelab`, `Terminus`, and LOGINs `qbittorrent`, `Prowlarr`, `Sonarr`,
`Radarr`, `Plex`, `nginx`, `NGINX Prod`. **Not everything is in Homelab**: Tailscale lives in
`Personal/Tailscale` (auth keys as fields, e.g. `op://Personal/Tailscale/CasaOs Auth Key`), Terminus
login in `Personal/Terminus`. (The qBittorrent password leaked as a literal in the deployment repo's
now-decommissioned `plex-qbittorrent-watchdog/watchdog.py` — still worth rotating.) Search all vaults when a title isn't found:
`op item list --format json | jq -r '.[] | select(.title|test("<name>";"i")) | "\(.vault.name)\t\(.title)"'`.

Rules:
- **Never** paste a retrieved secret value into a file, commit, logbook, or this repo. Reference
  secrets by their `op://` path instead.
- To wire a secret into a service, prefer reading it at run time (`op read`) or templating with
  `op inject`/`op run` on the server — do not bake literals into compose `.env` or scripts.


## Working conventions

- Document a service: create/update `./services/<service-name>/` with what you learned (ports, config
  paths, quirks, runbooks) and add/keep its row in `services/README.md` (service → host). Keep it
  server-truth, not guesses.
- Document a machine (disks, OS, users, SSH, cron/timers, hardware): `./hosts/<hostname>/`.
- Changing a casaos service: edit the compose file **on the server** under
  `/home/dgmneto/homelab/services/<svc>/`, then `docker compose up -d` in that directory.
- Changing a homelab-notebook service: edit `hosts/homelab-notebook/nixos/`, deploy per its README.

## MANDATORY — keep notes and logbooks current (every task)

This is the whole point of the repo. On **every** task, before you finish:

1. **Update the affected `services/<svc>/README.md` / `hosts/<host>/README.md`** if anything you learned or changed makes it
   stale — new port, path, quirk, integration, runbook step. Server-truth only.
2. **Append a logbook entry.** Two scopes of logbook exist:
   - `./LOGBOOK.md` — root, project-wide. Log every task here.
   - `./services/<svc>/LOGBOOK.md` — one per service. Also log here when a task touched that service.
   - `./hosts/<host>/LOGBOOK.md` — one per machine. Log here for host-level changes (disks, OS, users,
     cron/timers, NixOS deploys, hardware).
   A task that touched 2 services on one host's disk → 1 root entry + 2 service entries + 1 host entry.

Logbook rules:
- **Reverse chronological** — newest entry on top, directly under the header.
- One entry per task. Format:
  ```
  ## YYYY-MM-DD — <short title>
  What changed and why. Commands run on the server. Outcome (verified how).
  ```
- Use the real date. Record what was actually done/verified, not intentions. If a task only read
  state (no change), still log it as an investigation entry.

3. **Commit and push ASAP.** Every notes/logbook update must be `git commit`ted and `git push`ed to
   `origin main` (`git@github.com:dgmneto/homelab_second_brain.git`) as soon as the task is done —
   do not leave the working tree dirty between tasks. The repo is the durable record; an unpushed
   change is a lost change. **Cloud sessions are told to push to a `claude/<name>` branch: push there AND to `main`**
   (`git push origin HEAD:main`, after `git fetch origin main && git rebase origin/main`). On 2026-11-26 a session pushed only to its branch, so the
   next session couldn't see its z2m work and wrongly called it "unlogged".) (GitHub auth uses the 1Password SSH agent — if it is locked, signing
   fails; unlock it and retry. The on-disk `id_rsa` is the *homelab server* key, not GitHub's.)
