# Persistent "real" desktop browser for agents (added 2026-12-09).
#
# Goal: a browser that looks like an ordinary desktop Chrome to websites, not
# like automation. So it is a genuine, *headed* Google Chrome (not headless,
# not Chromium, no --enable-automation => navigator.webdriver is false) with a
# persistent profile, running in its own Wayland desktop (headless sway) that
# renders on the real Intel GPU (WebGL reports the real Intel UHD 600, not
# SwiftShader), with real fonts, the real sound card (PipeWire), the home
# residential IP, and a timezone/locale that match that IP. No fingerprint
# spoofing: a consistent real machine beats a faked one.
#
# Consumers:
#   - agents drive it over CDP at http://127.0.0.1:9333 (loopback only; anyone
#     with a shell on this box can drive it and use its logged-in sessions).
#     Hermes attaches via browser.cdp_url (see the note at the bottom).
#   - humans watch/drive it via noVNC: from any of the owner's tailnet devices (phone)
#     http://homelab-notebook.tailaec82a.ts.net:6080/vnc.html (Tailscale-identity gated),
#     or ssh -L 6081:127.0.0.1:6081 homelab-notebook -> http://localhost:6081/vnc.html.
# Ports are deliberately not the well-known 9222/5900/6080 (some anti-bot
# scripts probe localhost for those).
#
# Everything runs as user `browser` under its own systemd --user manager
# (linger), so it starts at boot without anyone logging in.
# Runbook: services/browser/README.md in the second brain.
{ pkgs, lib, ... }:

let
  user = "browser";
  home = "/var/lib/browser";
  cdpPort = 9333;
  vncPort = 5911;
  novncPort = 6081;
  # Phone/tailnet access: tailscale serve http://homelab-notebook.<tailnet>.ts.net:6080
  # -> a second websockify on 127.0.0.1:6082 that only admits these Tailscale logins
  # (serve sets Tailscale-User-Login for user-owned devices; tagged nodes get none).
  tailnetPort = 6080;
  gatedNovncPort = 6082;
  allowedTailnetUsers = [ "dgmneto@gmail.com" ];
  width = 1920;
  height = 1080;

  swayConfig = pkgs.writeText "browser-sway.conf" ''
    output * resolution ${toString width}x${toString height} position 0 0 bg #2e3440 solid_color
    default_border none
    default_floating_border none
    focus_follows_mouse no
    xwayland disable
    # Hand the Wayland socket to the user manager, then start the session units.
    exec ${pkgs.systemd}/bin/systemctl --user import-environment WAYLAND_DISPLAY SWAYSOCK
    exec ${pkgs.systemd}/bin/systemctl --user start browser-session.target
  '';

  # "Use system title bar and borders". With Chrome's own (client-side) frame on
  # Wayland, the window includes 10px shadow insets, so outerWidth/Height
  # (1940x1100) exceed the 1920x1080 screen: an impossible-on-real-hardware tell.
  # Re-asserted before every start (Chrome rewrites Preferences while running).
  chromePrefs = pkgs.writeShellScript "browser-chrome-prefs" ''
    f=${home}/chrome/Default/Preferences
    mkdir -p "$(dirname "$f")"
    [ -s "$f" ] || echo '{}' > "$f"
    ${pkgs.jq}/bin/jq -c '.browser.custom_chrome_frame = false' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
  '';

  # websockify auth plugin: allow only requests whose Tailscale-User-Login is listed.
  # With --web-auth it also guards the static noVNC page.
  tailscaleAuthPlugin = pkgs.writeTextDir "tailscale_auth.py" ''
    from websockify.auth_plugins import AuthenticationError

    class TailscaleUser:
        def __init__(self, src=None):
            self.allowed = {u.strip().lower() for u in (src or "").split(",") if u.strip()}

        def authenticate(self, headers, target_host, target_port):
            login = (headers.get("Tailscale-User-Login") or "").strip().lower()
            if login not in self.allowed:
                raise AuthenticationError(
                    log_msg="denied Tailscale-User-Login=%r" % login,
                    response_code=403, response_msg="Forbidden")
  '';

  # Restarting Chrome must not lose the profile; it lives in ${home}/chrome.
  chromeArgs = lib.concatStringsSep " " [
    "--user-data-dir=${home}/chrome"
    "--remote-debugging-address=127.0.0.1"
    "--remote-debugging-port=${toString cdpPort}"
    "--ozone-platform=wayland"
    "--no-first-run"
    "--no-default-browser-check"
    "--password-store=basic"
    "--hide-crash-restore-bubble"
    "--start-maximized"
    # Do NOT add: --headless, --enable-automation, --no-sandbox,
    # --remote-allow-origins (would let web pages reach CDP),
    # --disable-blink-features=AutomationControlled (itself a fingerprint).
  ];

  sessionEnv = {
    LANG = "en_GB.UTF-8";
    XDG_SESSION_TYPE = "wayland";
  };

  # User units are global in NixOS; these only start for the browser user.
  onlyBrowser = { ConditionUser = user; };
in
{
  nixpkgs.config.allowUnfreePredicate = pkg: builtins.elem (lib.getName pkg) [ "google-chrome" ];

  users.users.${user} = {
    isNormalUser = true; # no password, no keys: only reachable via sudo -u
    inherit home;
    createHome = true;
    homeMode = "700";
    linger = true;
    extraGroups = [ "video" "render" "audio" ];
    description = "Agent desktop browser";
  };

  # Mesa for the Intel GPU (sway gles2 renderer + Chrome GPU raster/WebGL).
  hardware.graphics.enable = true;

  # Real audio stack, so AudioContext/enumerateDevices look like a laptop's.
  security.rtkit.enable = true;
  services.pipewire = {
    enable = true;
    alsa.enable = true;
    pulse.enable = true;
  };

  # A normal desktop font set (an empty/odd font list is a classic bot tell).
  fonts = {
    enableDefaultPackages = true;
    packages = with pkgs; [
      noto-fonts
      noto-fonts-cjk-sans
      noto-fonts-color-emoji
      liberation_ttf
      dejavu_fonts
      ubuntu-classic
    ];
  };

  environment.systemPackages = with pkgs; [ google-chrome wayvnc wlr-randr ];

  systemd.user.targets.browser-session = {
    description = "Agent browser session (Chrome + VNC on headless sway)";
    bindsTo = [ "browser-sway.service" ];
    after = [ "browser-sway.service" ];
    unitConfig = onlyBrowser;
  };

  systemd.user.services.browser-sway = {
    description = "Headless sway compositor for the agent browser";
    wantedBy = [ "default.target" ];
    # sway runs `exec` lines via `sh -c`; user units' PATH has no sh.
    path = [ pkgs.bash pkgs.coreutils ];
    unitConfig = onlyBrowser;
    environment = sessionEnv // {
      WLR_BACKENDS = "headless";
      WLR_RENDERER = "gles2";
      WLR_LIBINPUT_NO_DEVICES = "1";
    };
    serviceConfig = {
      ExecStart = "${pkgs.sway}/bin/sway --config ${swayConfig}";
      Restart = "always";
      RestartSec = 5;
    };
  };

  systemd.user.services.browser-chrome = {
    description = "Google Chrome (agent browser, CDP on 127.0.0.1:${toString cdpPort})";
    wantedBy = [ "browser-session.target" ];
    partOf = [ "browser-session.target" ];
    after = [ "browser-sway.service" "pipewire.service" ];
    wants = [ "pipewire.service" "pipewire-pulse.service" "wireplumber.service" ];
    unitConfig = onlyBrowser;
    environment = sessionEnv;
    serviceConfig = {
      ExecStartPre = "${chromePrefs}";
      ExecStart = "${pkgs.google-chrome}/bin/google-chrome-stable ${chromeArgs}";
      Restart = "always";
      RestartSec = 5;
      # Keep HA & co. responsive on the 2-core Celeron.
      MemoryHigh = "2500M";
      MemoryMax = "3G";
      CPUWeight = 50;
      TimeoutStopSec = 20;
    };
  };

  systemd.user.services.browser-vnc = {
    description = "wayvnc for the agent browser (127.0.0.1:${toString vncPort})";
    wantedBy = [ "browser-session.target" ];
    partOf = [ "browser-session.target" ];
    after = [ "browser-sway.service" ];
    unitConfig = onlyBrowser;
    serviceConfig = {
      ExecStart = "${pkgs.wayvnc}/bin/wayvnc --max-fps=15 127.0.0.1 ${toString vncPort}";
      Restart = "always";
      RestartSec = 5;
    };
  };

  systemd.user.services.browser-novnc = {
    description = "noVNC web client for the agent browser (127.0.0.1:${toString novncPort})";
    wantedBy = [ "browser-session.target" ];
    partOf = [ "browser-session.target" ];
    after = [ "browser-vnc.service" ];
    unitConfig = onlyBrowser;
    serviceConfig = {
      # websockify directly: the `novnc` launcher script needs ps/which etc.
      ExecStart = "${pkgs.python3Packages.websockify}/bin/websockify --web ${pkgs.novnc}/share/webapps/novnc 127.0.0.1:${toString novncPort} 127.0.0.1:${toString vncPort}";
      Restart = "always";
      RestartSec = 5;
    };
  };

  systemd.user.services.browser-novnc-tailnet = {
    description = "noVNC for the tailnet, Tailscale-identity gated (127.0.0.1:${toString gatedNovncPort})";
    wantedBy = [ "browser-session.target" ];
    partOf = [ "browser-session.target" ];
    after = [ "browser-vnc.service" ];
    unitConfig = onlyBrowser;
    environment.PYTHONPATH = "${tailscaleAuthPlugin}";
    serviceConfig = {
      ExecStart = "${pkgs.python3Packages.websockify}/bin/websockify --web ${pkgs.novnc}/share/webapps/novnc --web-auth --auth-plugin tailscale_auth.TailscaleUser --auth-source ${lib.concatStringsSep "," allowedTailnetUsers} 127.0.0.1:${toString gatedNovncPort} 127.0.0.1:${toString vncPort}";
      Restart = "always";
      RestartSec = 5;
    };
  };

  # Publish the gated noVNC on the tailnet (plain HTTP inside WireGuard; the tailnet
  # has no HTTPS certs enabled). Serve config lives in tailscaled state; re-asserted here.
  systemd.services.browser-tailscale-serve = {
    description = "tailscale serve :${toString tailnetPort} -> gated noVNC";
    wantedBy = [ "multi-user.target" ];
    after = [ "tailscaled.service" "network-online.target" ];
    wants = [ "tailscaled.service" "network-online.target" ];
    serviceConfig = { Type = "oneshot"; RemainAfterExit = true; };
    script = ''
      for i in $(seq 1 30); do
        ${pkgs.tailscale}/bin/tailscale serve --bg --http=${toString tailnetPort} http://127.0.0.1:${toString gatedNovncPort} && exit 0
        sleep 5
      done
      exit 1
    '';
    preStop = "${pkgs.tailscale}/bin/tailscale serve --http=${toString tailnetPort} off || true";
  };

  # Hermes is NOT pinned here on purpose: changing services.hermes-agent.settings
  # restarts the gateway (kills live chats). Hermes attaches at runtime with
  # `/browser connect http://127.0.0.1:9333` or by setting browser.cdp_url in its
  # agent-managed config.yaml itself. See services/browser/README.md.
}
