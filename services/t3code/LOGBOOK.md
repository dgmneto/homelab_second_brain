# Logbook — t3code (T3 Code server, homelab-notebook)

Reverse-chronological. Newest entry on top.

## 2026-12-14 — Codex added (owner's ChatGPT plan), then updated to 0.177.4
Added `codex` to `t3code.nix`, first as `pkgsUnstable.codex` 0.165.0. Login: `codex login --device-auth` in tmux as t3code. The owner
entered the device code at auth.openai.com/codex/device, and `codex login status` then said `Logged in using ChatGPT`. Then the owner asked
to update it. nixpkgs was behind (nixpkgs-unstable 0.175.0, nixos-unstable 0.174.0, upstream 0.177.4) and compiles from source, so I
switched to upstream's static `codex-package-x86_64-unknown-linux-musl.tar.gz` (sha256 matches the release digest). The bare binary was
tried first; it lacked `codex-code-mode-host`. Also added `bubblewrap` to the service path. Two deploys (switch OK, system `running`),
t3code restarted, and the login survived. Verified: `codex exec` → "codex ok" with no code-mode warning; T3 `thread start --provider codex
--model gpt-6.3-astra --wait` → "T3 + Codex OK". The first T3 test with `gpt-5.4-mini` hung in `running`: that model isn't allowed on
ChatGPT plans. Smoke-test projects were removed with `--force`.

## 2026-12-13 — Installed: T3 Code server + Claude Code on the owner's subscription
New `t3code.nix`: user `t3code` (no sudo), `t3code.service` = `t3 serve` on :3773 (tailscale0-only firewall), server-only `t3code-server`
package (copied from nixpkgs-unstable's `t3code.unwrapped`, no Electron/Codex, 1.8 GiB instead of 3.7 GiB; the owner asked for "just the
server"), `claude-code` 2.1.312 from unstable (`allowUnfreePredicate` added to the `pkgsUnstable` import in `flake.nix`).
Claude login: `claude auth login --claudeai` in tmux as t3code. The owner approved the OAuth URL and pasted back the code, and `claude auth
status` shows loggedIn, claude.ai, subscriptionType pro. Verified: `claude -p` replies; tailnet `curl :3773` 200; LAN from casaos times out;
end to end `t3 thread start --provider claudeAgent --model claude-haiku-5-5 --wait` replied "T3 + Claude OK" (the smoke-test project was
then removed with `--force`). Gotcha found: the provider id is `claudeAgent`, not `claude`.
