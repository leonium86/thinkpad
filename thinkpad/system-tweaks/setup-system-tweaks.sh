#!/usr/bin/env bash
set -euo pipefail

# Opt-in Fedora / ThinkPad T480 host tweaks:
#   --multimedia  Enable RPM Fusion Free/Nonfree, swap ffmpeg-free -> ffmpeg, install intel-media-driver
#   --dot         Enable strict DNS-over-TLS (Quad9 primary + Cloudflare failover) in systemd-resolved
#   --boot        Disable NetworkManager-wait-online.service (~5s faster laptop boot)
#   --zram        Apply ZRAM-first vm sysctls (/etc/sysctl.d/99-zram-tuning.conf)
#   --journald    Cap systemd-journald disk usage at 200M (/etc/systemd/journald.conf.d/size.conf)
#   --mac-rand    Enable Wi-Fi scan & per-SSID stable MAC randomization in NetworkManager
#   --all         Apply all of the above

DO_MULTIMEDIA=false
DO_DOT=false
DO_BOOT=false
DO_ZRAM=false
DO_JOURNALD=false
DO_MAC_RAND=false
DRY_RUN=false
ANY_SELECTED=false

usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Apply reproducible Fedora / ThinkPad host tweaks. Pick one or more flags:
  --multimedia   Enable RPM Fusion Free/Nonfree, full ffmpeg, and nonfree intel-media-driver
  --dot          Configure strict DNS-over-TLS (Quad9 + Cloudflare) in systemd-resolved
  --boot         Disable NetworkManager-wait-online.service
  --zram         Apply ZRAM-first sysctl tuning (/etc/sysctl.d/99-zram-tuning.conf)
  --journald     Cap journald disk usage at 200M (/etc/systemd/journald.conf.d/size.conf)
  --mac-rand     Enable Wi-Fi scan & stable-ssid MAC randomization (/etc/NetworkManager/conf.d/10-mac-randomization.conf)
  --all          Run all tweaks above
  --dry-run      Preview actions without modifying the system or requiring root
  -h, --help     Show this help message
EOF
}

if [[ $# -eq 0 ]]; then
    usage
    exit 0
fi

for arg in "$@"; do
    case "$arg" in
        --multimedia) DO_MULTIMEDIA=true; ANY_SELECTED=true ;;
        --dot)        DO_DOT=true; ANY_SELECTED=true ;;
        --boot)       DO_BOOT=true; ANY_SELECTED=true ;;
        --zram)       DO_ZRAM=true; ANY_SELECTED=true ;;
        --journald)   DO_JOURNALD=true; ANY_SELECTED=true ;;
        --mac-rand)   DO_MAC_RAND=true; ANY_SELECTED=true ;;
        --all)
            DO_MULTIMEDIA=true
            DO_DOT=true
            DO_BOOT=true
            DO_ZRAM=true
            DO_JOURNALD=true
            DO_MAC_RAND=true
            ANY_SELECTED=true
            ;;
        --dry-run)    DRY_RUN=true ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            usage >&2
            exit 1
            ;;
    esac
done

if ! $ANY_SELECTED; then
    usage
    exit 0
fi

run() {
    if $DRY_RUN; then
        printf '  [dry-run] %s\n' "$*"
    else
        "$@"
    fi
}

write_file_root() {
    local target="$1"
    local mode="${2:-0644}"
    if $DRY_RUN; then
        cat >/dev/null
        echo "  [dry-run] write $target ($mode)"
        return 0
    fi
    mkdir -p "$(dirname "$target")"
    cat > "$target"
    chmod "$mode" "$target"
    chown root:root "$target"
    if command -v restorecon >/dev/null 2>&1; then
        restorecon -F "$target" >/dev/null 2>&1 || true
    fi
}

if ! $DRY_RUN && [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
    echo "Must run as root (re-run with sudo, or use --dry-run to preview)." >&2
    exit 1
fi

if $DO_MULTIMEDIA; then
    FVER="$(rpm -E %fedora)"
    echo "==> [multimedia] RPM Fusion Free/Nonfree, full ffmpeg & intel-media-driver (Fedora ${FVER})..."
    run dnf install -y \
        "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-${FVER}.noarch.rpm" \
        "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-${FVER}.noarch.rpm"
    run dnf swap -y ffmpeg-free ffmpeg --allowerasing
    run dnf update -y @multimedia --setopt="install_weak_deps=False" --exclude=PackageKit-gstreamer-plugin
    run dnf install -y intel-media-driver
fi

if $DO_DOT; then
    echo "==> [dot] Configuring strict DNS-over-TLS (Quad9 + Cloudflare)..."
    write_file_root /etc/systemd/resolved.conf.d/dot.conf 0644 <<'EOF'
[Resolve]
# Quad9 primary (malware/phishing blocking) + Cloudflare secondary, strict DNS-over-TLS
DNS=9.9.9.9#dns.quad9.net 149.112.112.112#dns.quad9.net 2620:fe::fe#dns.quad9.net 2620:fe::9#dns.quad9.net 1.1.1.1#cloudflare-dns.com 1.0.0.1#cloudflare-dns.com 2606:4700:4700::1111#cloudflare-dns.com 2606:4700:4700::1001#cloudflare-dns.com
DNSOverTLS=yes
Domains=~.
EOF
    run systemctl restart systemd-resolved
fi

if $DO_BOOT; then
    echo "==> [boot] Disabling NetworkManager-wait-online.service..."
    run systemctl disable NetworkManager-wait-online.service
fi

if $DO_ZRAM; then
    echo "==> [zram] Applying ZRAM-first vm sysctl tuning..."
    write_file_root /etc/sysctl.d/99-zram-tuning.conf 0644 <<'EOF'
# ZRAM-first memory tuning (primary swap is /dev/zram0 at pri=100; /swap/swapfile is pri=0)
vm.swappiness = 180
vm.page-cluster = 0
vm.watermark_boost_factor = 0
vm.watermark_scale_factor = 125
EOF
    run sysctl -p /etc/sysctl.d/99-zram-tuning.conf
fi

if $DO_JOURNALD; then
    echo "==> [journald] Capping journald disk usage at 200M..."
    write_file_root /etc/systemd/journald.conf.d/size.conf 0644 <<'EOF'
[Journal]
SystemMaxUse=200M
SystemMaxFileSize=50M
EOF
    run systemctl restart systemd-journald
fi

if $DO_MAC_RAND; then
    echo "==> [mac-rand] Enabling Wi-Fi MAC randomization in NetworkManager..."
    write_file_root /etc/NetworkManager/conf.d/10-mac-randomization.conf 0644 <<'EOF'
[device]
wifi.scan-rand-mac-address=yes

[connection]
wifi.cloned-mac-address=stable-ssid
EOF
    if command -v nmcli >/dev/null 2>&1; then
        run nmcli general reload conf
    fi
fi

echo "==> Done!"
