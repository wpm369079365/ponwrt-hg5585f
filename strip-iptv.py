#!/usr/bin/env python3
"""Remove IPTV (br-iptv) from the freshly cloned upstream source tree.

Why: the user does not watch IPTV. Upstream ships a China-Telecom style IPTV
setup that this build must not carry:

  files/etc/uci-defaults/99-custom-settings
      # 1.3  ... creates network.pon0_45 / pon0_50 bridge-ports,
               network.br_iptv (device "br-iptv") and network.iptv
               (static 169.254.50.2), plus the firewall zone "iptv" and the
               Allow-IPTV-IGMP / Allow-IPTV-Multicast rules
      # 2.   ... presets rtp2httpd to upstream_interface 'br-iptv' and
               external_m3u 'file:///www/iptv.m3u'
      chmod +x /etc/hotplug.d/iface/95-iptv-m3u-ip
      rewrites /www/iptv.m3u with the current LAN IP
  files/etc/hotplug.d/iface/95-iptv-m3u-ip
  files/www/iptv.m3u

Also drops files/etc/init.d/tailscale: the tailscale package is disabled by
plugins.config, so the overlay init script would be a dangling service that
runs /usr/sbin/tailscaled at boot and fails.

Everything else in the upstream tree is left byte-for-byte untouched.

Usage: strip-iptv.py <path-to-openwrt-source-root>
Exits non-zero if an expected marker is missing, so an upstream change that
renames these blocks fails the build instead of silently keeping IPTV.
"""
import os
import sys


def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def cut(lines, start_prefix, end_prefix, label):
    """Drop [start_prefix .. end_prefix) — end line is kept."""
    s = next((i for i, l in enumerate(lines) if l.startswith(start_prefix)), -1)
    if s < 0:
        die("start marker not found for %s: %r" % (label, start_prefix))
    e = next((i for i in range(s + 1, len(lines)) if lines[i].startswith(end_prefix)), -1)
    if e < 0:
        die("end marker not found for %s: %r" % (label, end_prefix))
    print("  cut %-28s lines %d-%d" % (label, s + 1, e))
    return lines[:s] + lines[e:]


def main():
    if len(sys.argv) != 2:
        die("usage: strip-iptv.py <openwrt-source-root>")
    root = sys.argv[1]
    files = os.path.join(root, "files")
    if not os.path.isdir(files):
        die("not a source tree with a files/ overlay: %s" % root)

    print("=== strip IPTV ===")

    # ---- 1. delete IPTV assets and the dangling tailscale init script ----
    for rel in (
        "etc/hotplug.d/iface/95-iptv-m3u-ip",
        "www/iptv.m3u",
        "etc/init.d/tailscale",
    ):
        p = os.path.join(files, rel)
        if os.path.isfile(p) or os.path.islink(p):
            os.remove(p)
            print("  removed files/%s" % rel)
        else:
            print("  skip (absent) files/%s" % rel)

    # ---- 2. strip the IPTV sections out of the uci-defaults script ----
    p = os.path.join(files, "etc/uci-defaults/99-custom-settings")
    if not os.path.isfile(p):
        die("missing %s" % p)
    with open(p, encoding="utf-8") as fh:
        src = fh.read()
    lines = src.split("\n")

    # # 1.3 network bridge + interface, and the firewall zone/rules block,
    # up to (not including) the rtp2httpd preset section.
    lines = cut(lines, "# 1.3 ", "# 2. ", "IPTV network + firewall")
    # # 2. rtp2httpd preset (points at br-iptv and /www/iptv.m3u).
    lines = cut(lines, "# 2. ", "if [ -f /etc/config/msd_lite ]", "rtp2httpd preset")

    # The standalone chmod for the IPTV hotplug script.
    before = len(lines)
    lines = [l for l in lines if "95-iptv-m3u-ip" not in l]
    if len(lines) == before:
        die("chmod line for 95-iptv-m3u-ip not found")

    # The /www/iptv.m3u LAN-IP rewrite block: LAN_IP=... through its "fi".
    s = next((i for i, l in enumerate(lines)
              if l.startswith("LAN_IP=$(uci -q get network.lan.ipaddr")), -1)
    if s < 0:
        die("LAN_IP / iptv.m3u rewrite block not found")
    e = next((i for i in range(s + 1, len(lines)) if lines[i].strip() == "fi"), -1)
    if e < 0:
        die("terminator of the LAN_IP / iptv.m3u block not found")
    print("  cut %-28s lines %d-%d" % ("iptv.m3u LAN-IP rewrite", s + 1, e + 1))
    lines = lines[:s] + lines[e + 1:]

    # Comments that describe the removed IPTV / Tailscale setup.
    lines = [
        l.replace("（IPTV 已隔离在 br-iptv，防止 mDNS/HomeKit/NDP 组播被 260s 老化剪枝）",
                  "（防止 mDNS/HomeKit/NDP 组播被 260s 老化剪枝）")
         .replace("允许经 Tailscale (tailscale0) 等受信任 VPN 接口直连 SSH（wan 与 iptv 仍由 fw4 默认拒绝）",
                  "允许经受信任 VPN 接口直连 SSH（wan 仍由 fw4 默认拒绝）")
        for l in lines
    ]

    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    # ---- 3. verify nothing functional is left behind ----
    with open(p, encoding="utf-8") as fh:
        after = fh.read()
    forbidden = [
        "br-iptv", "network.iptv", "network.br_iptv", "network.pon0_45",
        "network.pon0_50", "firewall.iptv", "allow_iptv", "iptv.m3u",
        "95-iptv-m3u-ip", "rtp2httpd",
    ]
    hits = [k for k in forbidden if k in after]
    if hits:
        die("IPTV references survived in 99-custom-settings: %s" % ", ".join(hits))
    for rel in ("etc/hotplug.d/iface/95-iptv-m3u-ip", "www/iptv.m3u",
                "etc/init.d/tailscale"):
        if os.path.exists(os.path.join(files, rel)):
            die("file still present: files/%s" % rel)
    print("OK: no IPTV bridge/interface/firewall/rtp2httpd left in files/")


if __name__ == "__main__":
    main()
