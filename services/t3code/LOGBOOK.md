# Logbook — t3code (T3 Code server, homelab-notebook)

Reverse-chronological. Newest entry on top.

## 2026-12-13 — Installed: T3 Code server + Claude Code on the owner's subscription
New `t3code.nix`: user `t3code` (no sudo), `t3code.service` = `t3 serve` on :3773 (tailscale0-only firewall), server-only `t3code-server`
package (copied from nixpkgs-unstable's `t3code.unwrapped`, no Electron/Codex, 1.8 GiB instead of 3.7 GiB; the owner asked for "just the
server"), `claude-code` 2.1.312 from unstable (`allowUnfreePredicate` added to the `pkgsUnstable` import in `flake.nix`).
Claude login: `claude auth login --claudeai` in tmux as t3code. The owner approved the OAuth URL and pasted back the code, and `claude auth
status` shows loggedIn, claude.ai, subscriptionType pro. Verified: `claude -p` replies; tailnet `curl :3773` 200; LAN from casaos times out;
end to end `t3 thread start --provider claudeAgent --model claude-haiku-5-5 --wait` replied "T3 + Claude OK" (the smoke-test project was
then removed with `--force`). Gotcha found: the provider id is `claudeAgent`, not `claude`.
