# Logbook — browser (agent desktop browser, homelab-notebook)

Reverse-chronological. Newest entry on top.

## 2026-12-09 — Phone access verified
The first attempt failed with "Safari can't find the server": the iOS Tailscale app had DNS off. After the user turned it on, the gate log
shows the iPhone's connection admitted and proxied to wayvnc (18:42:06). The identity gate is confirmed working for the owner's device.

## 2026-12-09 — Resilience test
kill -9 Chrome, kill -9 sway, `systemctl restart user@1002` (the boot path): after each one all 5 user units came back active and CDP
answered 200. The profile survived (FamilySearch cookies still there, `custom_chrome_frame:false`). `browser-tailscale-serve` is enabled and serve
config is present. Hermes and HA untouched. A real reboot is not yet tested.

## 2026-12-09 — Phone access via tailscale serve (identity-gated)
The user asked how to use the browser from the phone. The tailnet has no HTTPS certs, so a VNC password
(wayvnc RSA-AES needs WebCrypto = secure context) wasn't an option over http. Instead: a second websockify on `127.0.0.1:6082` with a small
auth plugin admitting only `Tailscale-User-Login: dgmneto@gmail.com` (`--web-auth`, so the page is gated too). System
unit `browser-tailscale-serve` runs `tailscale serve --bg --http=6080 http://127.0.0.1:6082`. Verified:
local without header 403, with header 200 + WebSocket 101; from this tagged Claude session over the tailnet 403 (log:
`denied Tailscale-User-Login=''`). Not verified from the iPhone itself (no access from here).

## 2026-12-09 — Created
Why: Hermes' browser tools (agent-browser + headless Nix Chromium) were blocked by FamilySearch/Imperva ("Error 15").
The user asked for a browser on the NixOS box that is indistinguishable from a normal computer's.
Built `hosts/homelab-notebook/nixos/browser.nix`: Google Chrome stable, headed, as a Wayland client of headless sway
(`WLR_BACKENDS=headless`, `WLR_RENDERER=gles2`) on the real GPU. It runs under user `browser`'s lingering systemd --user
manager. wayvnc `127.0.0.1:5911` + websockify/noVNC `127.0.0.1:6081` let a human watch and drive it. CDP is on `127.0.0.1:9333`.
Non-default ports, because anti-bot scripts probe 9222/5900. No spoofing flags.
Issues fixed while deploying: sway `exec` failed (no `sh` on the user unit PATH); the novnc launcher needs `ps`; the window
outer size was 1940×1100 on a 1920×1080 screen (Chrome's client-side frame shadow), fixed with
`browser.custom_chrome_frame=false` re-set by ExecStartPre.
Verified with `tools/fpcheck.py` on example.com + familysearch.org: webdriver false, brands Google Chrome 155, WebGL ANGLE Intel
UHD 600, screen and window 1920×1080, 2 cores/8 GB, 5 plugins, en-GB/Europe/London, audio in/out devices. FamilySearch served
its real homepage (cookie banner), not the Imperva block. VNC answers `RFB 003.008`; noVNC `/vnc.html` gives 200.
Hermes is **not** wired in Nix, since changing `services.hermes-agent.settings` restarts the gateway and Hermes asked
not to be restarted mid-session. It attaches with `/browser connect http://127.0.0.1:9333`.
