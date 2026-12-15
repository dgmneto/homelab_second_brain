# homelab-notebook — NixOS host (added 2026-10-08)

Second host. Runs natively (no Docker): [hermes](../../services/hermes/README.md), [pihole](../../services/pihole/README.md) (tailnet DNS, 53 + 80) and, since 2026-10-30/31, the **whole home-automation stack**: [Home Assistant](../../services/homeassistant/README.md) (8123), [zigbee2mqtt](../../services/z2mqtt/README.md) (8080), [mosquitto](../../services/mosquitto/README.md) (1883), [matter-server](../../services/matter/README.md) (5580); see [MIGRATION.md](../../services/homeassistant/MIGRATION.md). **Thread border router** (`otbr-agent` + `otbr-rcp-bridge`, [openthread.nix](nixos/openthread.nix), since 2026-11-30; radio = SLZB-MR5U radio 2 over TCP, see [thread](../../services/thread/README.md)). **Agent browser** ([browser.nix](nixos/browser.nix), since 2026-12-09): a headed Google Chrome as user `browser` (linger, systemd --user, headless sway on the Intel GPU), CDP `127.0.0.1:9333`, noVNC `127.0.0.1:6081`; see [browser](../../services/browser/README.md). **T3 Code server** ([t3code.nix](nixos/t3code.nix), since 2026-12-13): `t3 serve` as user `t3code` (**passwordless sudo: T3's agents have full control of the box** since 2026-12-15; they edit/deploy `~dgmneto/nixos` directly, so expect drift vs this repo) on tailnet-only `:3773`, driving Claude Code + Codex on the owner's subscriptions; see [t3code](../../services/t3code/README.md). Nightly `homelab-backup.timer` pushes their state to casaos over the LAN.
[casaos](../casaos/README.md) as user `hermes` (docker group, no sudo) and **pushes to this repo**,
so `git pull --rebase` before editing.

Layout:
- [nixos/](nixos/) — the system flake (`configuration.nix`, `hardware-configuration.nix`, `hermes.nix`, `pihole.nix`, `browser.nix`, `openthread.nix`, `t3code.nix`, `home-automation.nix` — HA stack staged, all toggles off; see
  [MIGRATION.md](../../services/homeassistant/MIGRATION.md)). Inputs include `nixpkgs-unstable` (HA, t3code, claude-code; imported with an unfree allow-list for `claude-code`) and a
  build-only output `homelab-notebook-ha-preview` — never `switch` to it.
  **This is the deploy source** (imported from the old `notebook_home_lab` repo, history kept; that repo
  is no longer checked out on the Mac).
- [hardware/](hardware/) — Blender scripts + printable outputs: `board/`, `childboard/`, `fan/`, and
  `case/` (10-inch 1U rack case; `case/build_case.py` reads its siblings via `HERE/..`, so keep the four
  dirs together). `hardware/photos/` holds source photos; `*.HEIC` are gitignored, local only.
- [LOGBOOK.md](LOGBOOK.md) — host-level changes (OS, NixOS deploys, hardware).

## Hardware

`192.168.11.21` (DHCP reservation on the UniFi router, bound to the NIC's MAC). **LAN NIC since 2026-11-30: USB 3 Ethernet dongle, ASIX AX88179B in CDC-NCM mode (`cdc_ncm` driver), MAC `ec:1a:c3:3f:13:17`, named `lan0`** by a MAC-matched link rule in `nixos/configuration.nix` (the kernel name was `enp0s21f0u1c2` and changes with the USB port). Wired to UniFi Office port 4, 1 Gbps. `matter-server --primary-interface` and HA `.storage/core.network` reference `lan0`. **Swapping the NIC again?** Move the router reservation to the new MAC (`services/unifi/tools/unifi.sh -X PUT api/s/default/rest/user/<_id> …`, see the UniFi README), update the MAC in the link rule, deploy, reboot. Otherwise the box comes up on a random DHCP IP and everything that points at `.21` breaks: HA → matter-server (`ws://192.168.11.21:5580`), the ha/z2m/hermes `*.intern` proxies, Pi-hole DNS for LAN devices, and the `from="192.168.11.21"`-restricted SSH keys on casaos (homelab-backup, hermes). The built-in `enp2s0` (Realtek RTL8168h / r8169, MAC `08:8f:c3:96:1a:67`) is unplugged and shows DOWN; that's expected. On 2026-11-15 it logged "Downshift … 100Mbps, check cabling!". Link health: `cat /sys/class/net/lan0/{speed,carrier_changes}` + `journalctl -k -b | grep -iE 'lan0|cdc_ncm'`. A few hundred `rx_dropped` is normal (unhandled multicast/protocols); `rx_errors` should stay 0. `lsusb` and `dig` are not installed (use `nix shell nixpkgs#usbutils` / `nslookup` from casaos). iperf3 is not installed on either host. Search casaos' `ip neigh` for it if the lease ever moves. When the box is unreachable, check from casaos: `ping 192.168.11.21` + `ip neigh show 192.168.11.21`. FAILED there means the box itself is off the LAN, not a Tailscale problem), Acer Aspire A315-34, Celeron N4020 (2 cores),
4 GB soldered RAM + SO-DIMM slot now populated (**11.7 GB total** per `free -m`, 2026-10-28; slot max 12 GB), 1 TB 5400 rpm HDD (partitions labelled
`HL-BOOT`/`HL-SWAP`/`HL-ROOT`). **The RTC does not keep time over a power loss**: after the 2026-11-15 crashes the box booted at 1 Jan, and the journal shows boots "starting" 2026-03-17 (uptime reads ~2875 days) until NTP syncs. So don't trust `uptime` or `--list-boots` dates; use `journalctl -b -1 | tail` for when the last boot ended. A side effect: `pihole-ftl-setup` fails at boot ("No DNS resolution available"), which leaves the system `degraded`. NixOS 26.05, **no Docker** — services are native NixOS modules.

## Access

```
ssh homelab-notebook        # dgmneto, ed25519 key that exists ONLY in 1Password ("homelab-notebook SSH")
```
- Key-only SSH, no passwords, no root login; `dgmneto` has **passwordless sudo**.
- **Tailscale** (since 2026-10-28): node `homelab-notebook` / `100.67.47.127`, `tag:server`, Tailscale SSH.
  User **`claude`** (wheel → passwordless sudo, no password/keys) is for agents: Claude cloud sessions
  `ssh homelab-notebook` as `claude` via the tailnet — no 1Password needed. Details:
  [services/tailscale](../../services/tailscale/README.md#homelab-notebook-node).
- **If 1Password is locked, you are locked out** — there is no `id_rsa` fallback on this host. Agents
  running while the user is away cannot reach it. (The Bash sandbox also can't reach the 1Password
  agent socket; run ssh/op commands with the sandbox disabled.)
- Config is the flake in this repo at `hosts/homelab-notebook/nixos/`. Deploy: rsync that dir to
  `homelab-notebook:nixos/`, then `sudo nixos-rebuild switch --flake path:.#homelab-notebook` in `~/nixos`.
  **Always `git diff` before deploying** — other sessions edit it too (a 2026-10-07 label change
  deployed unreviewed left the box in emergency mode; root is locked, so recovery needs the console +
  picking the previous generation in the systemd-boot menu).
- Builds are RAM-bound (4 GB + swap on HDD): big builds can take ~1 h and may push the box into heavy
  swap; if `nix-daemon` balloons, kill the build + `sudo systemctl restart nix-daemon` (progress kept).
  Run switches under `systemd-run` so an SSH drop can't kill them mid-activation. **Pass a PATH** —
  systemd-run's default PATH has none of NixOS's bin dirs, and nixos-rebuild-ng then dies at activation
  with `[Errno 2] No such file or directory: 'test'` (build succeeds, switch doesn't happen). Verified:
  ```
  cd ~/nixos && sudo systemd-run --wait --collect --unit=nixos-switch \
    -E PATH=/run/wrappers/bin:/run/current-system/sw/bin -p WorkingDirectory=$HOME/nixos \
    nixos-rebuild switch --flake path:.#homelab-notebook
  ```
- **As `claude`** you can't `cd ~dgmneto/nixos` (home is 0700): copy files with `… | ssh homelab-notebook "sudo -u dgmneto tee /home/dgmneto/nixos/<f>"`
  and run commands there via `sudo -u dgmneto bash -c 'cd ~/nixos && …'`; the `systemd-run` switch above works as-is with
  `-p WorkingDirectory=/home/dgmneto/nixos`. Pre-pihole snapshot of the box copy: `/home/dgmneto/nixos.bak-pre-pihole`.
- **Repo ↔ box drift (2026-10-28):** repo `nixos/hermes.nix` has a `hermes-restart` helper + polkit rule
  that has **never been deployed** — the box's `~/nixos/hermes.nix` is the older version, and the
  2026-10-28 Tailscale and Pi-hole deploys kept the box copy on purpose (all other files are in sync). Review before the next full deploy
  (`diff` box vs repo first).

