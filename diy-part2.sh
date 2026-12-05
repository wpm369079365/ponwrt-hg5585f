#!/usr/bin/env bash
# Runs inside the upstream source tree AFTER .config is generated (defconfig done).
# Job: merge our plugin overlay onto the upstream config, keeping all HW tuning.
set -euo pipefail

WS="$1"
[ -n "$WS" ] || { echo "usage: diy-part2.sh <workspace>"; exit 1; }

cd "$(pwd)"

echo "=== DIY-P2: merge upstream config + plugin overlay ==="
# Rebuild .config = upstream an7581.config + release.config + our overlay.
# kconfig.pl '+' is a BINARY operator (exactly two file operands):
#   + a b c  -> "Parse error" because the 3rd operand is left unconsumed.
# So merge in two passes: (an7581 + release) + overlay.
./scripts/kconfig.pl + \
    configs/an7581.config \
    configs/release.config > .config.base
./scripts/kconfig.pl + \
    .config.base \
    "$WS/plugins.config" > .config.new
mv .config.new .config
rm -f .config.base

# Upstream workflow also forces these kernel debug/BTF flags for eBPF + ccache.
sed -i '/^CONFIG_KERNEL_DEBUG_INFO_REDUCED=/d' .config
printf 'CONFIG_KERNEL_DEBUG_INFO=y\n# CONFIG_KERNEL_DEBUG_INFO_REDUCED is not set\nCONFIG_KERNEL_DEBUG_INFO_BTF=y\nCONFIG_KERNEL_DEBUG_INFO_BTF_MODULES=y\nCONFIG_KERNEL_MODULE_ALLOW_BTF_MISMATCH=y\nCONFIG_KERNEL_KPROBES=y\nCONFIG_KERNEL_BPF_EVENTS=y\n' >> .config
sed -i '/^CONFIG_DEVEL=/d; /^CONFIG_CCACHE=/d' .config
printf 'CONFIG_DEVEL=y\nCONFIG_CCACHE=y\n' >> .config

make defconfig

echo "===== selected device ====="
grep -E '^CONFIG_TARGET_DEVICE_airoha_an7581_DEVICE_.*=y$' .config || true
echo "===== target plugins ====="
grep -E '^CONFIG_PACKAGE_(honk|luci-app-honk|luci-app-ddns|ddns-scripts|vlmcsd|luci-app-vlmcsd|openlist|luci-app-openlist|luci-app-homeproxy|sing-box)=y$' .config || true
echo "===== proxies that must be OFF ====="
grep -E '^(# CONFIG_PACKAGE_(luci-app-homeproxy|sing-box|sing-box-tiny) is not set)' .config || true
echo "===== removed packages that must be OFF ====="
grep -E '^(# CONFIG_PACKAGE_(tailscale|luci-app-tailscale-community|luci-i18n-tailscale-community-zh-cn|rtp2httpd|luci-app-rtp2httpd|luci-i18n-rtp2httpd-zh-cn) is not set)' .config || true
echo "===== sanity: these must NOT be =y ====="
if grep -qE '^CONFIG_PACKAGE_(tailscale|rtp2httpd)=y$' .config; then
  echo "ERROR: tailscale/rtp2httpd still enabled after overlay merge" >&2
  grep -E '^CONFIG_PACKAGE_(tailscale|rtp2httpd)=y$' .config >&2
  exit 1
fi
echo "OK: tailscale and rtp2httpd are disabled"
echo "=== DIY-P2 done ==="
