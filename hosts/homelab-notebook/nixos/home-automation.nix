{ config, lib, pkgs, pkgsUnstable, ... }:

# Home-automation stack, migrating from casaos Docker in phases
# (plan + runbook: services/homeassistant/MIGRATION.md). Each service stays off until
# its phase; flip one toggle, deploy, cut over. The `homelab-notebook-ha-preview`
# flake output builds with everything on, to warm the store without switching.
let
  cfg = config.homelab.homeAutomation;
  casaos = {
    lan = "192.168.11.13";
    mosquitto = "192.168.14.82";
  };
  # State dirs copied nightly to casaos /footage (RAID1); this laptop is a single HDD.
  backupDirs = [ "hass" "zigbee2mqtt" "mosquitto" "private/matter-server" ];
in
{
  options.homelab.homeAutomation = {
    mosquitto.enable = lib.mkEnableOption "Mosquitto broker (phase 1)";
    zigbee2mqtt.enable = lib.mkEnableOption "zigbee2mqtt (phase 2)";
    matter.enable = lib.mkEnableOption "python-matter-server (phase 3)";
    homeAssistant.enable = lib.mkEnableOption "Home Assistant (phase 4)";
  };

  config = lib.mkMerge [
    {
      # HA and z2m address the broker by its old Docker DNS name. Map it here so the
      # phase-1 cutover is a hosts change, not an edit of both apps' configs.
      networking.hosts.${if cfg.mosquitto.enable then "127.0.0.1" else casaos.mosquitto} = [ "mosquitto" ];

      # Nightly push over the LAN (no Tailscale needed) to casaos user `nbbackup`, whose
      # authorized_keys forces `rrsync -wo /footage/backups/homelab-notebook` (write-only,
      # from 192.168.11.21 only). Key: /var/lib/homelab-backup/id_ed25519, generated on the box.
      # current/ = latest mirror; history/<date>/ = files changed or deleted that night,
      # pruned after 14 days by casaos /etc/cron.d/homelab-notebook-backup.
      programs.ssh.knownHosts.casaos = {
        hostNames = [ casaos.lan ];
        publicKey = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBxYWEfoHxVn+vZRSFCbn14/EbX31lhVh6obxpumvldr";
      };
      systemd.services.homelab-backup = {
        description = "Push home-automation state to casaos";
        after = [ "network-online.target" ];
        wants = [ "network-online.target" ];
        path = with pkgs; [ rsync openssh coreutils ];
        serviceConfig.Type = "oneshot";
        script = ''
          cd /var/lib
          dirs=()
          for d in ${lib.escapeShellArgs backupDirs}; do
            if [ -d "$d" ]; then dirs+=("$d"); fi
          done
          if [ ''${#dirs[@]} -eq 0 ]; then
            echo "nothing to back up yet"
            exit 0
          fi
          rsync -aR --delete --backup --backup-dir="/history/$(date +%F)" \
            -e "ssh -i /var/lib/homelab-backup/id_ed25519 -o BatchMode=yes" \
            "''${dirs[@]}" nbbackup@${casaos.lan}:/current/
        '';
      };
      systemd.timers.homelab-backup = {
        wantedBy = [ "timers.target" ];
        timerConfig = {
          OnCalendar = "*-*-* 03:23";
          Persistent = true;
          RandomizedDelaySec = "20m";
        };
      };
    }

    (lib.mkIf cfg.mosquitto.enable {
      # Same users as casaos. Hashes are copied from casaos' passwd at cutover into
      # root-only files on the box (never into this repo). No ACLs there, so readwrite #.
      services.mosquitto = {
        enable = true;
        persistence = true;
        listeners = [
          {
            port = 1883;
            users = lib.genAttrs [ "zigbee2mqtt" "homeassistant" "dgmneto" ] (user: {
              hashedPasswordFile = "/etc/mosquitto-secrets/${user}.hash";
              acl = [ "readwrite #" ];
            });
          }
        ];
      };
      networking.firewall.allowedTCPPorts = [ 1883 ];
    })

    (lib.mkIf cfg.zigbee2mqtt.enable {
      # The module overwrites configuration.yaml from these settings on every start,
      # so anything z2m mutates (devices, groups) and every secret lives in separate
      # files in /var/lib/zigbee2mqtt, split out of the casaos config at cutover.
      services.zigbee2mqtt = {
        enable = true;
        settings = {
          version = 5;
          mqtt = {
            base_topic = "zigbee2mqtt";
            server = "mqtt://mosquitto:1883";
            user = "zigbee2mqtt";
            password = "!secret.yaml mqtt_password";
            retain = true;
          };
          # Network-attached coordinator: SLZB-MR5U radio 1 (EFR32MG24) since 2026-11-24,
          # migrated from the SLZB-06M (192.168.11.228) by backup restore. Only ONE z2m may connect to it:
          # casaos' container must be `down` before this starts.
          serial = {
            port = "tcp://192.168.11.121:6638";
            adapter = "ember";
            baudrate = 115200;
            rtscts = false;
          };
          advanced = {
            log_level = "info";
            channel = 25;
            network_key = "!secret.yaml network_key";
            # z2m only resolves `!secret` for network_key and mqtt.password. These two
            # aren't secret anyway (the coordinator broadcasts them in its beacons).
            pan_id = 62;
            ext_pan_id = [ 183 78 140 21 176 218 0 157 ];
            timestamp_format = "YYYY-MM-DD HH:mm:ss.SSS";
            log_console_json = true;
            log_debug_to_mqtt_frontend = false;
            log_directories_to_keep = 10;
          };
          frontend = {
            enabled = true;
            port = 8080;
          };
          homeassistant.enabled = true;
          devices = "devices.yaml";
          groups = "groups.yaml";
          # Retired AVATTO TRVs (replaced by tado X, 2026-11-10). Force-removed but still had batteries,
          # so they rejoined; z2m's own `block` writes here, and the module would wipe it on restart.
          blocklist = [ "0xa4c138568aeec433" "0xa4c138cc9ea0e43d" "0xa4c13868ef0d6c52" ];
        };
      };
      networking.firewall.allowedTCPPorts = [ 8080 ];
      # The coordinator is on the LAN. Started before the network (2026-11-17 power-cut
      # boot), z2m hit ENETUNREACH, logged "Exiting..." and then hung with no Zigbee entities.
      # systemd still showed it active, so Restart=on-failure never fired.
      systemd.services.zigbee2mqtt = {
        after = [ "network-online.target" ];
        wants = [ "network-online.target" ];
      };
    })

    (lib.mkIf cfg.matter.enable {
      # Fabric state goes in /var/lib/private/matter-server (DynamicUser). Pin the
      # interface so it never advertises on tailscale0.
      services.matter-server = {
        enable = true;
        openFirewall = true;
        extraArgs = {
          primary-interface = "lan0"; # USB dongle, see configuration.nix
          # The module defaults to 4939; the fabric admin in casaos' storage was created
          # under upstream's default 0xFFF1. A mismatch makes the server try a new admin on
          # fabric 1 and crash ("fabricId of 1 collides with an existing FabricAdmin").
          vendorid = 65521;
        };
      };
      # Discovery is mDNS: multicast answers arrive as new inbound packets, so
      # conntrack won't pass them. (Operational traffic is outbound UDP, fine.)
      networking.firewall.allowedUDPPorts = [ 5353 ];

      # Thread: the SLZB-MR5U is our primary border router for LAN -> Thread traffic.
      # Both BRs advertise the OMR prefix, so the kernel load-balances (ECMP) over them.
      # When the Apple TV's forwarding breaks (Tailscale on tvOS: 2026-11-11, 11-28, 11-30),
      # every tado hashed to it goes unavailable. Pin the prefix to the MR5U with a
      # lower metric. The ECMP RA route stays underneath as a fallback. The timer drops
      # the pin while the MR5U's Thread isn't router/leader, so HA isn't sent into a dead
      # BR during an MR5U reboot. The Thread network itself is untouched (no re-pairing).
      # See services/thread/README.md.
      systemd.services.thread-route-pin = {
        description = "Pin the Thread OMR route to the SLZB-MR5U border router";
        after = [ "network-online.target" ];
        wants = [ "network-online.target" ];
        path = [ pkgs.iproute2 pkgs.curl pkgs.coreutils ];
        serviceConfig.Type = "oneshot";
        script = ''
          prefix=fde9:b6c5:757::/64          # OMR prefix (services/thread/README.md)
          gw=fe80::90da:72ff:fefa:b910       # MR5U link-local (EUI-64 of 92:da:72:fa:b9:10)
          state=$(curl -s -m 5 http://192.168.11.121:8080/node/state | tr -d '"' || true)
          case "$state" in
            router|leader) ip -6 route replace "$prefix" via "$gw" dev lan0 metric 50 ;;
            *) echo "MR5U thread state '$state': unpinning"
               ip -6 route del "$prefix" via "$gw" dev lan0 metric 50 2>/dev/null || true ;;
          esac
        '';
      };
      systemd.timers.thread-route-pin = {
        wantedBy = [ "timers.target" ];
        timerConfig = { OnBootSec = "30s"; OnUnitActiveSec = "30s"; AccuracySec = "5s"; };
      };

      # A power cut mid-write (2026-11-15) truncated chip.json at 4096 bytes. matter-server
      # then "reset" it: a new root CA and fabric, 0 nodes, and every tado showed
      # unavailable until the file was restored from the casaos backup. Guard it: keep a
      # last-good copy and restore it instead of letting the server start a new fabric.
      # This is a separate unit, not an ExecStartPre=+ on matter-server. The module's
      # RootDirectory=/PrivateUsers= hide /var/lib/private even from "+" commands: the
      # guard there saw no chip.json and exited 0 (tried 2026-11-18).
      systemd.services.matter-server = {
        after = [ "network-online.target" "matter-chip-json-guard.service" ];
        wants = [ "network-online.target" ];
        requires = [ "matter-chip-json-guard.service" ];
      };
      systemd.services.matter-chip-json-guard = {
        description = "Keep a last-good matter-server chip.json; restore it if corrupt";
        before = [ "matter-server.service" ];
        serviceConfig.Type = "oneshot";
        path = with pkgs; [ coreutils jq ];
        script = ''
          d=/var/lib/private/matter-server
          f=$d/chip.json
          [ -e "$f" ] || { echo "no $f yet"; exit 0; }
          if jq -e '."sdk-config"."f/1/r"' "$f" >/dev/null 2>&1; then
            cp -p "$f" "$d/chip.json.lastgood.tmp" && sync "$d/chip.json.lastgood.tmp" \
              && mv "$d/chip.json.lastgood.tmp" "$d/chip.json.lastgood"
            echo "chip.json ok; saved chip.json.lastgood"
          elif [ -e "$d/chip.json.lastgood" ]; then
            echo "chip.json is corrupt; restoring chip.json.lastgood" >&2
            mv "$f" "$d/chip.json.corrupt-$(date +%s)"
            cp -p "$d/chip.json.lastgood" "$f"
          else
            echo "chip.json is corrupt and there is no lastgood copy; not starting (it would create a new fabric). Restore it from casaos /footage/backups/homelab-notebook/history/*/private/matter-server/" >&2
            exit 1
          fi
        '';
      };
    })

    (lib.mkIf cfg.homeAssistant.enable {
      services.home-assistant = {
        enable = true;
        # nixos-26.05 ships 2026.5.x; casaos' config is from 2026.10.4 and HA can't
        # load a config from a newer version. Take HA from unstable until stable catches up.
        package = pkgsUnstable.home-assistant;
        # Keep the UI-managed configuration.yaml copied from casaos (trusted_proxies
        # must list the proxies' LAN IPs: nginxProd 192.168.14.33, nginxIntern .34).
        config = null;
        extraComponents = [
          "default_config"
          "analytics"
          "apple_tv"
          "backup"
          "cast"
          "co2signal"
          "go2rtc"
          "google_translate"
          "homekit"
          "matter"
          "met"
          "mobile_app"
          "mqtt"
          "radio_browser"
          "samsungtv" # discovered on the LAN (not configured); flow needs getmac
          "homekit_controller" # discovered HomeKit devices; flow needs aiohomekit
          "shopping_list"
          "smlight"
          "sonos"
          "thread"
          "unifiprotect"
          "webostv"
          "zha"
          # tapo_control (HACS) declares these as manifest dependencies; onvif's library
          # (onvif-zeep-async) was missing, so the integration failed at every boot.
          "onvif"
          "ffmpeg"
          "stream"
          "wake_on_lan" # PC wake button (divinos-pc, 30:C5:99:5E:2F:14)
          "ping" # PC on/off status sensor
          "shelly" # Bike Charger plug (Shelly Plus Plug UK, 192.168.11.252)
          "command_line" # Satisfactory server status sensor (ssh to divinos-pc)
        ];
        # octopus_energy moved to HACS 2026-11-10: the Nix copy was a read-only store symlink, so
        # HACS updates failed (Errno 13 on its /tmp backup). Its only requirement, pydantic, is below.
        customComponents = [ ];
        # hacs, espsomfy_rts, zoned_heating, octopus_energy and tapo_control stay as plain dirs in
        # /var/lib/hass/custom_components (copied from casaos; the module only prunes
        # symlinks). Nix HA can't pip-install, so provide their requirements here.
        extraPackages = ps: with ps; [
          aiogithubapi
          aiofiles
          websocket-client
          pydantic # octopus_energy (HACS)
          # tapo_control (HACS) 7.2.15 pins pytapo==3.4.32; nixpkgs has 3.4.19 (same deps, so only
          # version + hash change). Bump here when HACS bumps the pin: manifest.json "requirements".
          (pytapo.overridePythonAttrs (_: rec {
            version = "3.4.32";
            src = pkgs.fetchPypi {
              pname = "pytapo";
              inherit version;
              hash = "sha256-dx2U94fiJFAXSZul5kUimBnQyi2Atc5njLfZ64pfxH4=";
            };
            doCheck = false;
          }))
          python-kasa # tapo_control: "python-kasa[speedups]>=0.10.2"
        ];
      };
      # 8123 UI, 21064 HomeKit bridge ("HASS Bridge"), 1400 Sonos event callbacks
      # (speakers connect back to HA), 5353 mDNS + 1900 SSDP discovery (inbound multicast).
      networking.firewall.allowedTCPPorts = [ 8123 21064 1400 ];
      networking.firewall.allowedUDPPorts = [ 5353 1900 ];
    })
  ];
}
