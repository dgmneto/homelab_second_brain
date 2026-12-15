# T3 Code (https://t3.codes): web/desktop/phone control plane for coding agents,
# here driving Claude Code and Codex on the owner's subscriptions. Added 2026-12-13.
#
#   - `t3 serve` runs as user `t3code` (home /var/lib/t3code). Since 2026-12-15 it has FULL
#     CONTROL of the box (owner's request): wheel = passwordless sudo, and the unit has no
#     sandboxing (NoNewPrivileges/ProtectSystem/PrivateTmp would block sudo and writes to /etc,
#     /boot). T3's default permission mode is already "Full access". State: ~/.t3.
#   - restartIfChanged = false: an agent's own `nixos-rebuild switch` must not restart T3 (it
#     would kill the agent mid-activation). Restart T3 by hand after changing this module.
#   - Agents get host instructions from /etc/t3code/AGENTS.md (below): imported into the
#     owner-editable ~/.claude/CLAUDE.md, and linked as ~/.codex/AGENTS.md.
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

  agentInstructions = pkgs.writeText "t3code-AGENTS.md" ''
    # You are an agent on homelab-notebook, running under T3 Code

    - Host: `homelab-notebook`, NixOS 26.05, 2-core Celeron N4020, 11.7 GB RAM, 1 TB HDD (slow).
      LAN 192.168.11.21 (USB NIC `lan0`), tailnet `homelab-notebook` / 100.67.47.127.
      It also runs Home Assistant (8123), zigbee2mqtt (8080), mosquitto (1883), matter-server (5580),
      the Thread border router (otbr-agent), Pi-hole (DNS for the tailnet and LAN), Hermes, and an agent
      browser. Keep them running.
    - You run as user `t3code` with **passwordless sudo**: you can change anything on this machine.
    - **System config** is a NixOS flake at `/home/dgmneto/nixos` (dir owned by `dgmneto`, mode 0700):
      read and edit it with `sudo -u dgmneto`. Its canonical copy is the GitHub repo
      `dgmneto/homelab_second_brain`, under `hosts/homelab-notebook/nixos/`; that repo also has a README
      and LOGBOOK for every host and service. You can't push to it from here, so when you change the
      box copy, tell the owner exactly which files changed so the repo can be synced.
    - **Before editing** a flake file, back it up: `cp f f.bak-pre-<what>-<yyyymmdd>`.
    - **Build** before switching:
      `sudo -u dgmneto bash -c 'cd ~/nixos && nix build --no-link path:.#nixosConfigurations.homelab-notebook.config.system.build.toplevel'`
      Builds are RAM-bound and can take a long time. Never switch to `homelab-notebook-ha-preview`.
    - **Switch** only through systemd-run (this runs it outside T3's cgroup and gives it a PATH):
      `sudo systemd-run --wait --collect --unit=nixos-switch -E PATH=/run/wrappers/bin:/run/current-system/sw/bin -p WorkingDirectory=/home/dgmneto/nixos nixos-rebuild switch --flake path:.#homelab-notebook`
    - `t3code.service` (which runs you) has restartIfChanged=false, so a switch never restarts T3. To
      restart T3 itself, which ends your turn: `sudo systemd-run --on-active=30 systemctl restart t3code`.
    - Root login is locked. If a deploy breaks boot, recovery needs the physical console. Be careful with
      `hardware-configuration.nix`, networking (`lan0`), boot, and users.
  '';
in
{
  users.users.${user} = {
    isNormalUser = true; # no password, no keys: reached via `sudo -u t3code -i`
    inherit home;
    createHome = true;
    homeMode = "700";
    description = "T3 Code server (coding agents)";
    extraGroups = [ "wheel" ]; # passwordless sudo (security.sudo.wheelNeedsPassword = false)
  };

  environment.etc."t3code/AGENTS.md".source = agentInstructions;

  # `t3`, `claude` and `codex` for interactive use (pairing, login) on the box.
  environment.systemPackages = [ t3server claude-code codex ];

  systemd.tmpfiles.rules = [
    "d ${home}/projects 0755 ${user} users -"
    "d ${home}/.codex 0755 ${user} users -"
    "L ${home}/.codex/AGENTS.md - - - - /etc/t3code/AGENTS.md" # L: never replaces an existing file
  ];

  systemd.services.t3code = {
    description = "T3 Code server";
    wantedBy = [ "multi-user.target" ];
    wants = [ "network-online.target" ];
    restartIfChanged = false; # see header: a switch run by an agent must not kill it
    after = [ "network-online.target" "tailscaled.service" ];
    # What the agents get on PATH: sudo (setuid wrappers) and the whole system profile first.
    path = [ "/run/wrappers" "/run/current-system/sw" ] ++ (with pkgs; [
      claude-code codex bubblewrap # codex sandboxes commands with bwrap
      bashInteractive coreutils findutils gnugrep gnused gawk diffutils patch
      gnutar gzip unzip xz which file procps less
      git gh openssh curl wget jq ripgrep fd tree
      nodejs python3 gnumake gcc
      nix
    ]);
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
      # Import the host instructions into Claude's user memory without clobbering the
      # owner's own notes there.
      ExecStartPre = pkgs.writeShellScript "t3code-claude-md" ''
        f=${home}/.claude/CLAUDE.md
        mkdir -p ${home}/.claude
        grep -qxF '@/etc/t3code/AGENTS.md' "$f" 2>/dev/null || printf '\n@/etc/t3code/AGENTS.md\n' >> "$f"
      '';
      ExecStart = "${t3server}/bin/t3 serve --host 0.0.0.0 --port ${toString port} --no-browser ${home}/projects";
      Restart = "on-failure";
      RestartSec = 10;
      # Share the box fairly with Home Assistant & co. (11.7 GB RAM, 2 cores). Nix builds run
      # in nix-daemon and switches via systemd-run, both outside this cgroup.
      MemoryMax = "4G";
      CPUWeight = 50;
      # Deliberately no NoNewPrivileges/ProtectSystem/PrivateTmp: agents have full control.
    };
  };

  # Tailnet only; the LAN keeps 3773 closed.
  networking.firewall.interfaces.tailscale0.allowedTCPPorts = [ port ];
}
