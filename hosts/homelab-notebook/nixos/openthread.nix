{ pkgs, ... }:

# Thread border router (OTBR) on homelab-notebook, using the SLZB-MR5U's radio 2 as a
# network RCP ("Matter over Thread" mode in the SLZB UI). Since 2026-11-30.
# Why: the on-device OTBR in SLZB-OS has no NAT64, so only the Apple TV gave the tado
# devices internet (tado app/cloud). ot-br-posix here does NAT64, so Thread keeps
# internet if the Apple TV goes away. Same Thread network (Apple Home's dataset, pushed
# once via REST; state persists in /var/lib/thread). See services/thread/README.md.
let
  mr5u = "192.168.11.121";
  rcpPort = 7638; # SLZB "port2" = radio 2 socket
  tty = "/run/otbr-rcp/tty";
  ot-ctl = "${pkgs.openthread-border-router}/bin/ot-ctl";
in
{
  services.openthread-border-router = {
    enable = true;
    backboneInterfaces = [ "lan0" ];
    radio.url = "spinel+hdlc+uart://${tty}?uart-baudrate=460800";
    logLevel = "notice";
    # REST on localhost:8081 (HA's otbr integration uses it).
  };

  # The radio is reached over TCP; otbr-agent wants a tty, so socat makes a pty for it.
  systemd.services.otbr-rcp-bridge = {
    description = "PTY bridge to the SLZB-MR5U Thread RCP (radio 2, TCP ${toString rcpPort})";
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    wantedBy = [ "multi-user.target" ];
    before = [ "otbr-agent.service" ];
    unitConfig.Upholds = [ "otbr-agent.service" ];
    serviceConfig = {
      RuntimeDirectory = "otbr-rcp";
      ExecStart = "${pkgs.socat}/bin/socat -d pty,raw,echo=0,link=${tty},mode=600 tcp:${mr5u}:${toString rcpPort},nodelay,keepalive";
      Restart = "always";
      RestartSec = 5;
    };
  };

  systemd.services.otbr-agent = {
    # A new pty after a bridge restart needs a new agent.
    bindsTo = [ "otbr-rcp-bridge.service" ];
    after = [ "otbr-rcp-bridge.service" ];
    # NAT64 (OpenThread's translator, IPv4 side 192.168.255.0/24) is not persisted: enable it on every start.
    serviceConfig.ExecStartPost = [
      "${pkgs.bash}/bin/bash -c 'for i in $(seq 1 30); do ${ot-ctl} nat64 enable && exit 0; sleep 1; done; exit 1'"
    ];
  };

  # This host is a BR, so it must reach Thread directly via wpan0 (kernel route, metric 256).
  # NetworkManager installs the other BRs' RA route-info (RIO) routes at its default metric
  # (~105), which beat wpan0 and sent matter-server's traffic out via the Apple TV.
  # Put NM's IPv6 routes (incl. the default route) above 256.
  networking.networkmanager.settings.connection."ipv6.route-metric" = 300;

  # NAT44 for NAT64's IPv4 side.
  networking.nat = {
    enable = true;
    externalInterface = "lan0";
    internalIPs = [ "192.168.255.0/24" ];
  };
}
