# t3code — T3 Code server (homelab-notebook)

[T3 Code](https://t3.codes) server driving **Claude Code on the owner's Claude subscription** (Pro) and, since 2026-12-14, **Codex on the owner's ChatGPT plan**. Added 2026-12-13.
**Server only**: there is no desktop app or browser UI on the box. Clients are the T3 phone app, the T3 desktop app on another
machine, or `app.t3.codes`, connected over the tailnet.

Config: [`hosts/homelab-notebook/nixos/t3code.nix`](../../hosts/homelab-notebook/nixos/t3code.nix), deployed like every notebook
module (see the [host README](../../hosts/homelab-notebook/README.md#access)).

## Layout
| What | Where |
|---|---|
| Unit | `t3code.service` (system), runs `t3 serve --host 0.0.0.0 --port 3773 --no-browser /var/lib/t3code/projects` |
| User | `t3code` (normal user, **wheel → passwordless sudo since 2026-12-15**, no password/keys; `sudo -u t3code -i`). **Agents have full control of the box.** |
| T3 state | `/var/lib/t3code/.t3/userdata` (`statev2.sqlite`, `secrets/`, `logs/`); no `settings.json` until something is changed from defaults |
| Claude login | `/var/lib/t3code/.claude/.credentials.json` (OAuth, `claude auth login --claudeai`) |
| Codex login | `/var/lib/t3code/.codex/auth.json` (ChatGPT, `codex login --device-auth`) |
| Projects | `/var/lib/t3code/projects` (the default cwd; clone repos here) |
| Port | `3773`: the firewall opens it **on `tailscale0` only**. Verified 2026-12-13: tailnet → 200, LAN (from casaos) → timeout. |
| Limits | `MemoryMax=4G`, `CPUWeight=50` only. No sandboxing (removed 2026-12-15; see below). `restartIfChanged = false`. |
| Agent instructions | `/etc/t3code/AGENTS.md` (Nix-managed, in `t3code.nix`): imported into `~/.claude/CLAUDE.md` by an `ExecStartPre` that appends `@/etc/t3code/AGENTS.md` once; linked as `~/.codex/AGENTS.md` (tmpfiles `L`) |
| Owner's HA access | Added by the owner via T3 on 2026-12-15 (not Nix-managed): `~/.config/hass/token`, exported with `HASS_SERVER` from `~/.profile`, and a note in `~/.claude/CLAUDE.md`. Don't overwrite that file. |

Packages come from the flake's `nixpkgs-unstable` input (26.05's `t3code` is 0.0.24, too old). Running versions: **t3 0.1.5**,
**claude-code 2.1.312**, node 26.13 (2026-12-13); **codex 0.177.4** (2026-12-14).

**Codex is not from nixpkgs.** nixpkgs compiles it from Rust source and lags behind: pinned unstable had 0.165, current unstable 0.175,
while upstream was at 0.177.4. Compiling it on this Celeron takes hours. `t3code.nix` packages OpenAI's static musl release
**`codex-package-x86_64-unknown-linux-musl.tar.gz`**, pinned by sha256. Use the *package* tarball, not the bare `codex-…-musl.tar.gz`:
the bare binary warns `Code Mode is unavailable … codex-code-mode-host … not found`. The package ships that helper plus
`codex-exec-server` and its own `bwrap`/`rg`. **Update Codex:** look up the asset's digest on the release page (the GitHub API
is blocked from cloud sessions; query it from the box with
`nix shell nixpkgs#curl nixpkgs#jq -c bash -c 'curl -sSfL https://api.github.com/repos/openai/codex/releases/tags/rust-v<ver> | jq …'`).
Then set `version` and the hash (hex → SRI) and deploy. Both logins survive the update.

### Why a custom `t3server` package
nixpkgs' `t3code` = the Electron desktop app + the server, wrapped with Codex/gh/git on PATH: **3.7 GiB closure**. `t3code.nix` builds
`t3code-server` from the already-built `t3code.unwrapped` by copying only `libexec/t3code/{node_modules,apps/server}` and wrapping
`node …/apps/server/dist/bin.mjs` (which is all upstream's `bin/t3` is). `disallowedReferences` makes the build fail if Electron or the
unwrapped package sneaks back in. Result: 1.8 GiB, no Electron/GTK/Codex, no `.desktop` file. Nothing is compiled. The server still
contains the small web client it serves for pairing links.

## Full control (since 2026-12-15)
The owner wants T3's agents able to make **any** change to the system. T3's default permission mode is already **Full access** (Settings →
Threads → New threads → Permissions; per-thread override in the composer). The OS-level pieces in `t3code.nix`:
- `t3code` is in `wheel`. `security.sudo.wheelNeedsPassword = false` (in `configuration.nix`), so it has passwordless sudo.
- **No `NoNewPrivileges`, `ProtectSystem` or `PrivateTmp`**. `NoNewPrivileges` alone makes sudo fail ("no new privileges" flag), and
  `ProtectSystem=full` mounts `/etc`, `/usr` and `/boot` read-only for everything the service starts, even as root.
- The service `path` starts with `/run/wrappers` (setuid sudo) and `/run/current-system/sw` (the whole system profile).
- **`restartIfChanged = false`**. An agent that runs `nixos-rebuild switch` from inside T3 would otherwise get T3 restarted, and itself
  killed, mid-activation. Verified on deploy: the switch left t3code untouched. **So after changing `t3code.nix`, restart T3 yourself**:
  `sudo systemctl restart t3code` from an SSH session. First check no agent turn is running (`pgrep -u t3code -a`; an idle claude
  process uses about 0% CPU and has no children). From inside T3, use `sudo systemd-run --on-active=30 systemctl restart t3code`.
- Agents are told how to deploy safely (back up, build, switch via `systemd-run`, report changed files) by `/etc/t3code/AGENTS.md`.
  Agents can't push to GitHub (no credentials yet), so **a change an agent makes to `~dgmneto/nixos` is drift until someone copies it into
  this repo**. Diff box vs repo before every deploy (host README), and back-port anything new.
Verified 2026-12-15 through T3 threads on both `claudeAgent` and `codex`: `sudo -n id -u` → `0`; writing `/etc` as root works;
`sudo -u dgmneto` reads `~dgmneto/nixos/flake.nix`; both agents quote the systemd-run switch command from the instructions.
Security consequence: anyone who can pair a T3 client (tailnet plus a pairing token) is root on the box running Home Assistant. Treat
pairing tokens accordingly.

## Use it
**Pair a client** (a token is valid for 5 min by default, single use; treat it like a password):
```
ssh homelab-notebook 'sudo -u t3code -i t3 pair --ttl 15m'
```
It prints a URL with the **LAN IP** (`http://192.168.11.21:3773/pair#token=…`), but **the LAN is firewalled**. Swap the host for
`homelab-notebook.tailaec82a.ts.net:3773` (or `100.67.47.127:3773`) and open it on a tailnet device, or in the T3 phone app add it under
**Settings → Environments → Add**. It's plain HTTP (the tailnet has no HTTPS certs). That's fine for the phone and desktop apps, but
`app.t3.codes` requires HTTPS, so it won't work until Tailscale HTTPS is enabled (then `t3 serve --tailscale-serve`).
The service also prints a startup pairing token to the journal on every start; it expires and is only readable with sudo.
Paired sessions last until they go unused for 30 days. Manage them with `sudo -u t3code -i t3 auth session --help`.

**From the CLI on the box** (talks to the running server):
```
sudo -u t3code -i
t3 project add --title myrepo ~/projects/myrepo
t3 thread start --provider claudeAgent --model claude-sonnet-… --wait . "do X"   # cwd inside the project
t3 thread list . ; t3 thread show <id>
t3 project remove --force <id>     # plain remove fails with invalid_request if the project still has threads
```
**The Claude provider instance id is `claudeAgent`**, not `claude`: `--provider claude` returns `Provider instance "claude" is disabled for
project …`, which looks like a settings problem but isn't. `claudeAgent` and `codex` are enabled by default. Both are installed and logged in. Model
slugs are in `~/.t3/userdata/model-manifest.json` (`claude-haiku-5-5`, `claude-opus-4-7`, …).
**Codex on a ChatGPT plan rejects API-only models**: `gpt-5.4-mini` → `The 'gpt-5.4-mini' model is not supported when using Codex
with a ChatGPT account`. Inside T3, that thread then just sits in `running` with no reply. Use the model `codex exec` picks by default
(`gpt-6.3-astra` on 2026-12-14; check the `model:` line of `codex exec "say ok"`). Thread ids print as `mcp:<uuid>`, and
`t3 thread show` needs the `mcp:` prefix.

## Runbook
- **Status/logs:** `systemctl status t3code`, `journalctl -u t3code -f`.
- **Claude login:** `sudo -u t3code -i claude auth status` (expect `loggedIn: true`, `subscriptionType`). **Re-login** (headless): run
  `claude auth login --claudeai` inside tmux as t3code (`nix build --no-link --print-out-paths nixpkgs#tmux` prints the man output too; use
  the `…-tmux-X/bin/tmux` path). It prints a `claude.com/cai/oauth/authorize…` URL. The owner opens it and pastes back the code it shows
  (`<code>#<state>`). Send it with `tmux send-keys -l`, then `Enter`; it answers `Login successful.` Quick test:
  `sudo -u t3code -i bash -c 'cd ~/projects && claude -p "say ok"'`.
- **Codex login:** `sudo -u t3code -i codex login status` (expect `Logged in using ChatGPT`). **Re-login:** start `codex login --device-auth`
  in tmux as t3code. It prints `https://auth.openai.com/codex/device` and a one-time code (valid 15 min). The owner enters the code there;
  nothing needs pasting back. Test: `codex exec --skip-git-repo-check "say ok"`. In a login shell it warns that bubblewrap isn't on PATH;
  that's harmless. The service has `bubblewrap` on its PATH, and codex falls back to its bundled bwrap anyway.
- **Update:** t3/claude-code: bump `nixpkgs-unstable` in `flake.lock` and deploy. Codex: bump `version` + hash in `t3code.nix` (see above). **Never** `t3 update` or `t3 service install`: they download non-Nix
  binaries or user units that don't run or that conflict on NixOS. Claude's self-updater is off (`DISABLE_AUTOUPDATER=1`).
- **Agents' tools:** the unit's `path` (git, gh, node, python3, gcc/make, rg, fd, jq, curl, nix, …). Add to `t3code.nix` if an agent needs more.
  There's no GitHub credential or git identity for `t3code` yet. Set up `gh auth login` / `git config --global user.*` as t3code if
  agents should push.
- **T3's built-in agent browser** downloads a generic headless Chromium, which won't run on NixOS. Not set up. The
  [browser](../browser/README.md) service is the box's real browser.
