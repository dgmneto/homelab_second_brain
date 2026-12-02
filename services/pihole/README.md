# pihole

Ad-blocking DNS server for the **whole tailnet** (and the LAN, if a device points at it). Runs on
[homelab-notebook](../../hosts/homelab-notebook/README.md) as native NixOS modules
(`services.pihole-ftl` + `services.pihole-web`), declared in
[`hosts/homelab-notebook/nixos/pihole.nix`](../../hosts/homelab-notebook/nixos/pihole.nix). Installed 2026-10-28
(pihole 6.4.2, FTL 6.7.1, web 6.6, from nixpkgs 26.05).

| | |
|---|---|
| DNS | `100.67.47.127:53` (tailnet), `192.168.11.21:53` (LAN), TCP+UDP |
| Web UI | `http://100.67.47.127/admin/` (or `http://192.168.11.21/admin/`, `http://pi.hole/admin/` when using it as DNS). Plain HTTP on port 80 (tailnet is WireGuard-encrypted anyway) |
| Upstreams | `1.1.1.1`, `1.0.0.1`, `9.9.9.9`; DNSSEC on |
| Blocklists | StevenBlack unified hosts (~82k) + **HaGeZi Multi PRO** adblock format (~239k, added 2026-11-29); ~320k unique. Refreshed weekly by `pihole-gravity.timer` (Sun ~04:17) |
| Listening mode | `ALL` — required, tailnet clients (100.64/10) are not a "local" subnet so the default `LOCAL` refuses them. The NixOS firewall is the guard (53 + 80 open) |
| Query logs | kept 90 days (`queryLogDeleter`) |
| State | `/var/lib/pihole` (gravity.db, FTL db), config `/etc/pihole/pihole.toml` (generated, read-only) |

## Web UI password
Not in the nix store or this repo. `FTLCONF_webserver_api_password=<pw>` lives in **`/etc/pihole-secrets.env`**
(root 0600, generated randomly on the box 2026-10-28), loaded via `EnvironmentFile=` on `pihole-ftl`. If
the file is missing the UI has **no password**. To get it into 1Password (from the Mac):
```
ssh homelab-notebook 'sudo cat /etc/pihole-secrets.env' | cut -d= -f2- | \
  xargs -I{} op item create --vault Homelab --category login --title "Pi-hole" \
  --url http://100.67.47.127/admin/ 'password={}'
```
To change it: edit the file, `sudo systemctl restart pihole-ftl`.
Settings are **read-only** from the UI (`misc.readOnly`, module default) — change them in `pihole.nix`
and redeploy. Allow/deny-listing individual domains in the UI still works (that's gravity.db, not toml).

## Phones / any device on every network (Tailscale DNS)
> Status 2026-11-29: **not set** in the admin console (see tailscale README) — off home Wi-Fi the iPhone gets no blocking.
> iOS runs one VPN at a time: Proton VPN on = Tailscale off (Proton's NetShield blocks instead).
Done in the **Tailscale admin console → DNS** (one-time, tailnet-wide):
1. *Nameservers → Global nameservers → Add nameserver → Custom* → `100.67.47.127`.
2. Enable **Override DNS servers** (aka "Override local DNS") so devices use it instead of whatever
   Wi-Fi/cellular hands out.
3. Keep MagicDNS on (ts.net names still work; 100.100.100.100 forwards everything else to Pi-hole).

On the phone: Tailscale app connected, and **Use Tailscale DNS settings** on (default). iOS: in the
Tailscale app enable *VPN On Demand* / keep it connected; Android: set Tailscale as *Always-on VPN*, and
Private DNS = *Off* or *Automatic* (a named Private DNS provider bypasses Pi-hole).

Servers deliberately opt out: casaos and homelab-notebook run `--accept-dns=false`, so they keep the router's
DNS and Pi-hole can't loop to itself or take the homelab down with it.

**Fallback (no downtime) = a public *ad-blocking* resolver, not a plain one.** Clients don't honour
primary/secondary order (iOS spreads queries), so a plain public fallback (1.1.1.1, router) leaks ads.
Chosen 2026-11-29 (user wants public fallback, *not* a second Pi-hole): **AdGuard DNS** `94.140.14.14` /
`94.140.15.15` (IPv6 `2a10:50c0::ad1:ff`) next to Pi-hole — queries that land there are still ad-blocked.
- LAN device manual DNS: `192.168.11.21`, `94.140.14.14` (nothing else).
- Tailscale admin → DNS → global nameservers: `100.67.47.127` + `94.140.14.14`, Override DNS servers on.
Cost: queries answered by AdGuard skip Pi-hole's log/allowlist, and `pi.hole` won't resolve via it.

## Gotchas
- **StevenBlack misses most in-app ad networks** (amazon-adsystem `aps` subdomains, moloco, bidmachine,
  appsflyer — seen 2026-11-29 on the iPhone). Fixed by adding HaGeZi Pro the same day.
- **Adding a list to `lists` in pihole.nix: `nixos-rebuild switch` alone does NOT apply it** (the setup oneshot
  isn't re-run). After the switch: `sudo systemctl start pihole-ftl-setup` — it adds the new list + runs
  gravity, then exits 1 because the old list already exists (`database_error`); that's expected → `sudo systemctl
  reset-failed pihole-ftl-setup`. Verify: `sudo -u pihole $(dirname $(readlink -f /run/current-system/sw/bin/pihole-FTL 2>/dev/null || echo))/pihole-FTL sqlite3 /var/lib/pihole/gravity.db 'select id,number,address from adlist'`
  (`pihole-FTL` is not on PATH; take the store path from `systemctl show -p ExecStart pihole-ftl`).
- **"Still seeing ads" = a non-Pi-hole DNS server next to it.** Clients (iOS especially) do NOT treat the
  list as primary/fallback; they spread queries across all servers. An iPhone Wi-Fi "Configure DNS → Manual"
  with `192.168.11.21` + `192.168.11.1` + the router's IPv6 (`2a02:8012:882b::1`) leaks most ad lookups
  through the UDR (2026-11-29). Use **only** Pi-hole (`192.168.11.21` on LAN). Also bypasses: iCloud Private
  Relay (Safari DNS goes via Apple), named Private DNS/DoH in browsers, and ads served from the same domain as
  content (YouTube, Instagram) — DNS can't block those at all.
- **"App X still shows ads although its ad domains are blocked" = cached creatives.** Game ad SDKs (AppLovin MAX,
  Unity, Mintegral, Vungle…) pre-download ads to disk whenever DNS lets them (cellular, another VPN, before a list
  was added) and play them later offline. Check the launch in the FTL db (status 1 for all ad hosts = Pi-hole did
  its job), then **delete + reinstall the app on Pi-hole Wi-Fi**. Flow Free (2026-12-02) was fully blocked this way.
- No `dig`/`sqlite3` on the box: `nix-shell -p dnsutils --run 'dig +short @127.0.0.1 doubleclick.net'`;
  per-client counts: `sudo nix-shell -p sqlite --run "sqlite3 -readonly /var/lib/pihole/pihole-FTL.db < q.sql"`
  (pipe the SQL via a file — nested quoting over ssh breaks). The box itself resolves via the router (`getent`
  shows real ad IPs there — expected, `--accept-dns=false`).
- **Re-running `pihole-ftl-setup.service` fails** (`database_error`) — it re-adds the already-present list.
  It's a one-shot at boot; gravity still gets built. Don't use it to refresh lists — use
  `sudo systemctl start pihole-gravity` (or `sudo -u pihole pihole -g`).

## Checks
```
dig +short @100.67.47.127 doubleclick.net   # 0.0.0.0 = blocked
dig +short @100.67.47.127 example.com       # real IPs
systemctl status pihole-ftl; systemctl list-timers pihole-gravity
```
