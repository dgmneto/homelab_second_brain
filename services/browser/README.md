# browser — agent desktop browser (homelab-notebook)

A persistent, **headed Google Chrome** that looks to websites like an ordinary desktop Chrome, for agents
(Hermes, Claude sessions) to browse with, and for you to watch, log in and solve captchas in. Added 2026-12-09.

Config: [`hosts/homelab-notebook/nixos/browser.nix`](../../hosts/homelab-notebook/nixos/browser.nix) (deployed
like every notebook module, see the [host README](../../hosts/homelab-notebook/README.md#access)).

## Why it passes as a normal browser
- **Real Chrome, headed, not automation-launched**: Google Chrome stable (not Chromium, so the UA brands say
  "Google Chrome"), no `--headless`, no `--enable-automation` → `navigator.webdriver === false`, no "controlled by
  automated software" bar, normal plugin list.
- **Real GPU**: headless *sway* (wlroots) renders with the Intel UHD 600 via gles2, Chrome runs as a native Wayland
  client, so WebGL reports the real Intel renderer, not SwiftShader/llvmpipe (the usual Xvfb tell).
- **Real machine**: 1920×1080 desktop, 2 cores / 8 GB `deviceMemory` (true values), PipeWire on the laptop's real
  HDA card (audio devices exist), a normal Linux font set (Noto, DejaVu, Liberation, Ubuntu, emoji).
- **Consistent locale**: `en-GB`, Europe/London, home residential IP. No spoofing anywhere: spoofed fingerprints are
  inconsistent and get caught; a consistent real Linux desktop doesn't.
- **Persistent profile** at `/var/lib/browser/chrome`: cookies, logins and history survive restarts, like a person's
  browser. Log in once (via VNC) and agents reuse the session.
- Ports are not the well-known 9222/5900/6080, which some anti-bot scripts probe on localhost.

Verified 2026-12-09: FamilySearch, which served Hermes' headless Chromium an Imperva "Error 15" block, serves this
browser its normal homepage. (The block was the fingerprint, not the IP: `217.155.23.76` is the home residential line,
and the "Proxy IP" on an Imperva error page is Imperva's own edge, not a proxy of ours. No residential proxy needed.)

What it **can't** hide (it's on the client, not the browser): automation behaviour (instant clicks, no mouse
movement) and CDP side effects of the driving library (e.g. `Runtime.enable` leaks). And keep Chrome current:
an outdated Chrome version is itself a signal, so bump `flake.lock` regularly (nixos-26.05 tracks Chrome stable).

## Layout
Everything runs as unix user **`browser`** (home `/var/lib/browser`, 0700, groups video/render/audio, no login) under
its own `systemd --user` manager, started at boot by linger. User units (global in NixOS, gated by `ConditionUser=browser`):

| Unit | What | Listens |
|---|---|---|
| `browser-sway.service` | headless sway, 1920×1080, wantedBy default.target; starts `browser-session.target` | Wayland `wayland-1` |
| `browser-chrome.service` | `google-chrome-stable`, MemoryMax 3G, CPUWeight 50 | CDP `127.0.0.1:9333` |
| `browser-vnc.service` | wayvnc (no auth, so loopback only) | `127.0.0.1:5911` |
| `browser-novnc.service` | noVNC web client + websockify, no auth (SSH-tunnel use) | `127.0.0.1:6081` |
| `browser-novnc-tailnet.service` | noVNC, Tailscale-identity gated (`tailscale_auth.TailscaleUser` plugin) | `127.0.0.1:6082` |
| `browser-tailscale-serve.service` (system) | `tailscale serve --http=6080 → 127.0.0.1:6082` | tailnet `:6080` |
| `pipewire` / `wireplumber` | audio (socket-activated) | — |

## Use it
**From the phone (or any of your tailnet devices):** with the Tailscale app connected, open
<http://homelab-notebook.tailaec82a.ts.net:6080/vnc.html?autoconnect=1&resize=scale> → you're in the browser's desktop.
No password: `tailscale serve` (unit `browser-tailscale-serve`) forwards to a second websockify
(`browser-novnc-tailnet`, `127.0.0.1:6082`) whose auth plugin admits only `Tailscale-User-Login: dgmneto@gmail.com`
(list in `browser.nix` → `allowedTailnetUsers`). Tagged nodes (casaos, Claude sessions) get no identity header → 403,
and so does anyone else's device. Plain HTTP because the tailnet has no HTTPS certs enabled (`CertDomains: null`); traffic
is still WireGuard-encrypted. Got a 403 on your own device? Check
`journalctl --user -u browser-novnc-tailnet` (as browser, see Runbook), which logs `denied Tailscale-User-Login='…'`.
Verified from the iPhone 2026-12-09: passed the gate, WebSocket connected to wayvnc (the 404s in the log are icon requests, harmless).
Tip: Safari's Share → Add to Home Screen makes it an app icon.
**"Safari can't find the server"** = the phone isn't resolving MagicDNS names (2026-12-09, iPhone online on the tailnet,
nothing reached the box). The **IP URL doesn't work** as a workaround: serve only answers its own hostnames
(`http://100.67.47.127:6080` → connection closed). **Confirmed cause 2026-12-09: the iOS Tailscale app's DNS setting was off**; turning it on fixed it (and is
also required for Pi-hole ad-blocking on the phone). Check on the phone: Tailscale app → Settings → *Use Tailscale DNS settings*
on; iCloud Private Relay / Wi-Fi *Limit IP Address Tracking* off; no other DNS profile (Settings → General → VPN & Device
Management → DNS). Tailnet side was verified fine: `tailscale dns status` → MagicDNS on, split route `ts.net.`.

**Watch / drive it yourself (log in to sites, solve a captcha):** from the Mac
```
ssh -N -L 6081:127.0.0.1:6081 homelab-notebook
```
then open <http://localhost:6081/vnc.html> → Connect. (Or point a VNC client at a `-L 5911:127.0.0.1:5911` tunnel.)
Close the tab when done; Chrome keeps running.

**From an agent on the box:** CDP at `http://127.0.0.1:9333` (`/json/version` gives the websocket URL).
Playwright: `chromium.connectOverCDP('http://127.0.0.1:9333')`, then use the **existing** context
(`browser.contexts()[0]`) — a `newContext()` is an incognito-like context without the profile's logins.
From a Claude cloud session: `ssh -N -L 9333:127.0.0.1:9333 homelab-notebook` and connect to localhost.

**Hermes:** not pinned in Nix on purpose: changing `services.hermes-agent.settings` restarts the gateway and kills live
chats. Attach at runtime instead:
- for the current session: `/browser connect http://127.0.0.1:9333` (sets `BROWSER_CDP_URL`, no restart), or
- permanently: `browser.cdp_url: http://127.0.0.1:9333` in the profile's agent-managed `config.yaml`.

With a `cdp_url` set, Hermes' `browser_*` tools drive this Chrome instead of its private headless Chromium
(agent-browser + `/etc/profiles/per-user/hermes/bin/chromium`). Leave `browser.camofox` and
`browser.use_real_profile` alone: Camofox needs a separate Firefox-based server, and real-profile mode launches a
local Chrome profile. A persistent profile is what this service already provides.
Only the default profile should use it. gmail-agent reads untrusted email and shouldn't get your logged-in browser.

## Security
CDP = full control of the browser, **including every site you're logged into**. It's bound to loopback, but any user
with a shell on homelab-notebook (dgmneto, claude, hermes) can use it. Don't log this browser into anything you
wouldn't hand to those agents (bank, primary Google account…). VNC/noVNC have no password and are loopback-only for
the same reason; reach them through SSH tunnels or the identity-gated tailnet URL. Never open them on the firewall.

## Resilience (verified 2026-12-09)
- Every unit is `Restart=always`, `RestartSec=5`. The default start limit (5 starts per 10 s) can't trip at that pace, so a
  crash loop keeps retrying forever.
- `kill -9` Chrome → back in ~5 s, same profile (cookies and prefs kept). `kill -9` sway → `browser-session.target` (BindsTo
  sway) stops Chrome/VNC/noVNC, sway restarts and re-starts the target → everything back.
- Boot: `browser` has linger, so `user@1002` starts at boot and pulls `browser-sway` from `default.target`. Simulated with
  `systemctl restart user@1002` → all units back, CDP 200. Tailnet serve: the config persists in tailscaled state, and the
  enabled `browser-tailscale-serve` oneshot re-asserts it. Not yet seen across a real reboot.
- **Gotcha:** `nixos-rebuild switch` does **not** restart these *user* units when `browser.nix` changes. After a deploy run
  `systemctl --user daemon-reload` + restart the changed `browser-*` units as browser (Runbook), or `sudo systemctl restart user@1002`.

## Runbook
```
# status (as root/claude)
sudo -u browser XDG_RUNTIME_DIR=/run/user/$(id -u browser) systemctl --user status 'browser-*'
sudo -u browser XDG_RUNTIME_DIR=/run/user/$(id -u browser) journalctl --user -u browser-chrome -n 50
# restart Chrome only (profile is kept)
sudo -u browser XDG_RUNTIME_DIR=/run/user/$(id -u browser) systemctl --user restart browser-chrome
# is CDP up?
curl -s http://127.0.0.1:9333/json/version
```
- `--user` commands need `XDG_RUNTIME_DIR` set, otherwise "Failed to connect to bus".
- **Fingerprint self-check**: [`tools/fpcheck.py`](tools/fpcheck.py) opens a throwaway tab over CDP, prints what bot
  detectors read and saves a screenshot. Needs Python with `websockets`; Hermes' env has it:
  ```
  scp services/browser/tools/fpcheck.py homelab-notebook:/tmp/   # or pipe it through ssh "cat > /tmp/fpcheck.py"
  ssh homelab-notebook '$(ls -d /nix/store/*-hermes-agent-env/bin/python3 | head -1) /tmp/fpcheck.py https://example.com/ /tmp/fp.png'
  ```
  Expected (verified 2026-12-09): `webdriver: false`; brands `Google Chrome 155 / Chromium 155`; UA
  `X11; Linux x86_64 … Chrome/155.0.0.0`; WebGL `ANGLE (Intel, Mesa Intel(R) UHD Graphics 600 (GLK 2), OpenGL ES 3.2)`;
  screen 1920×1080×24 and **window outer 1920×1080** (inner 1920×993); 2 cores / 8 GB; 5 plugins; `en-GB`,
  Europe/London; mediaDevices audioinput + audiooutput. Anything else = regression.
- **Window bigger than the screen?** (outer 1940×1100 vs screen 1920×1080) Chrome's own Wayland frame adds 10px
  shadow insets, which no real maximized window has. Fixed by "Use system title bar and borders"
  (`browser.custom_chrome_frame=false` in `Default/Preferences`). `browser-chrome`'s `ExecStartPre` re-sets it with jq
  before every start, so a wiped profile gets it back.
- **Gotchas hit while building it:** sway runs `exec` lines via `sh -c`, and user units' PATH has no `sh`
  (`execve failed: No such file or directory`), so the unit gets `path = [ bash coreutils ]`. The `novnc` launcher script
  needs `ps`, so the unit runs `websockify --web …/share/webapps/novnc` directly. `vaInitialize failed` and
  UPower DBus errors in the Chrome journal are harmless (no VA-API driver installed; no UPower = desktop-style battery API).
- Rolling it back: remove `./browser.nix` from `flake.nix` and deploy. Linger stops with the user being removed; the
  profile stays in `/var/lib/browser` until deleted.
- Wipe the profile (logs out of everything): stop `browser-chrome`, `rm -rf /var/lib/browser/chrome`, start it.
