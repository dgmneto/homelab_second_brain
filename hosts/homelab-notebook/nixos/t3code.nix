# T3 Code (https://t3.codes): web/desktop/phone control plane for coding agents,
# here driving Claude Code and Codex on the owner's subscriptions. Added 2026-12-13.
#
#   - `t3 serve` runs as the unprivileged user `t3code` (home /var/lib/t3code, no sudo,
#     not in wheel): agents it starts can only touch that home. State: ~/.t3.
#   - Claude Code is signed in once as that user (`claude auth login`, OAuth on the
#     subscription); credentials live in /var/lib/t3code/.claude/.credentials.json.
#   - Listens on 0.0.0.0:3773, but the firewall opens 3773 on tailscale0 only, so it is
#     reachable from the tailnet (and loopback), not the LAN. T3's own pairing tokens
#     gate every client: mint one with
#       sudo -u t3code -i t3 pair --ttl 15m
#     and open the printed URL with the host swapped to
#     http://homelab-notebook.tailaec82a.ts.net:3773 (or 100.67.47.127:3773).
#   - Server only: nixpkgs' `t3code` bundles the Electron desktop app and Codex (~2 GB of
#     closure). `t3server` below copies just the server runtime (node_modules +
#     apps/server) out of the nixpkgs build and wraps it with node, so no Electron, no
#     desktop entry, no Codex. (The server still ships the small web client it serves to
#     pairing links / app.t3.codes; the phone and desktop apps talk to its API.)
#   - Packages come from nixpkgs-unstable (26.05's t3code is 0.0.24, far behind). Update
#     them by bumping flake.lock, never with `t3 update` / the in-app updater (they
#     download non-Nix binaries that don't run on NixOS).
# Runbook: services/t3code/README.md in the second brain.
{ pkgs, pkgsUnstable, ... }:

let
  user = "t3code";
  home = "/var/lib/t3code";
  port = 3773;
  claude-code = pkgsUnstable.claude-code;
  # OpenAI Codex CLI, on the owner's ChatGPT plan (added 2026-12-14). Upstream's static musl
  # release binary, not nixpkgs: nixpkgs builds it from Rust source and lags (unstable had 0.165
  # when 0.177 was out; compiling it here takes hours). Bump: set version + the asset's sha256
  # from https://github.com/openai/codex/releases/tag/rust-v<version>
  # (codex-package-x86_64-unknown-linux-musl.tar.gz; hex -> SRI with `nix hash convert`).
  # The full "package" tarball, not the bare codex binary: it carries the helpers codex looks for
  # next to itself (codex-code-mode-host, codex-exec-server, bundled bwrap + rg).
  codex = pkgs.stdenvNoCC.mkDerivation rec {
    pname = "codex";
    version = "0.177.4";
    src = pkgs.fetchurl {
      url = "https://github.com/openai/codex/releases/download/rust-v${version}/codex-package-x86_64-unknown-linux-musl.tar.gz";
      hash = "sha256-VyPFHHFTLtSxT4QqE3ixZi7IkxZGE/Y5qmGmvbEySOk=";
    };
    sourceRoot = ".";
    dontConfigure = true;
    dontBuild = true;
    dontStrip = true;
    dontPatchELF = true; # static musl binaries
    installPhase = "mkdir -p $out && cp -r bin codex-path codex-resources codex-package.json $out/";
    meta.mainProgram = "codex";
  };

  upstream = pkgsUnstable.t3code; # desktop + server; only used at build time
  t3server = pkgs.runCommand "t3code-server-${upstream.version}" {
    nativeBuildInputs = [ pkgs.makeBinaryWrapper ];
    disallowedReferences = [ upstream.unwrapped pkgsUnstable.electron_44 ];
  } ''
    src=${upstream.unwrapped}/libexec/t3code
    dst=$out/libexec/t3code
    mkdir -p $dst/apps $out/bin
    cp -a $src/node_modules $dst/
    cp -a $src/apps/server $dst/apps/
    chmod -R u+w $out
    find $dst -xtype l -delete  # links into the desktop app that we left out
    makeWrapper ${pkgsUnstable.nodejs_26}/bin/node $out/bin/t3 \
      --add-flags $dst/apps/server/dist/bin.mjs \
      --set-default T3CODE_RESOURCE_MONITOR_PATH ${upstream.resourceMonitor}/bin/t3-resource-monitor
  '';
in
{
  users.users.${user} = {
    isNormalUser = true; # no password, no keys: reached via `sudo -u t3code -i`
    inherit home;
    createHome = true;
    homeMode = "700";
    description = "T3 Code server (coding agents)";
  };

  # `t3`, `claude` and `codex` for interactive use (pairing, login) on the box.
  environment.systemPackages = [ t3server claude-code codex ];

  systemd.tmpfiles.rules = [ "d ${home}/projects 0755 ${user} users -" ];

  systemd.services.t3code = {
    description = "T3 Code server";
    wantedBy = [ "multi-user.target" ];
    wants = [ "network-online.target" ];
    after = [ "network-online.target" "tailscaled.service" ];
    # What the agents get on PATH.
    path = with pkgs; [
      claude-code codex bubblewrap # codex sandboxes commands with bwrap
      bashInteractive coreutils findutils gnugrep gnused gawk diffutils patch
      gnutar gzip unzip xz which file procps less
      git gh openssh curl wget jq ripgrep fd tree
      nodejs python3 gnumake gcc
      nix
    ];
    environment = {
      HOME = home;
      # Nix manages claude-code; its self-updater can't write to the store.
      DISABLE_AUTOUPDATER = "1";
      # The first readiness probe on this 2-core Celeron can be slow.
      T3CODE_CLAUDE_PROBE_TIMEOUT_MS = "60000";
    };
    serviceConfig = {
      User = user;
      Group = "users";
      WorkingDirectory = "${home}/projects";
      ExecStart = "${t3server}/bin/t3 serve --host 0.0.0.0 --port ${toString port} --no-browser ${home}/projects";
      Restart = "on-failure";
      RestartSec = 10;
      # Share the box fairly with Home Assistant & co. (11.7 GB RAM, 2 cores).
      MemoryMax = "4G";
      CPUWeight = 50;
      NoNewPrivileges = true;
      PrivateTmp = true;
      ProtectSystem = "full";
    };
  };

  # Tailnet only; the LAN keeps 3773 closed.
  networking.firewall.interfaces.tailscale0.allowedTCPPorts = [ port ];
}
