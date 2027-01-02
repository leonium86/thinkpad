#!/usr/bin/env bash
set -euo pipefail

# Install (or uninstall) power-profile-guard: automatically drops
# performance / throughput-performance back to balanced on AC unplug or
# battery boot. Never overrides balanced or power-saver choices.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DST="/usr/local/bin/power-profile-guard"
UNIT_DST="/etc/systemd/system/power-profile-guard.service"
RULE_DST="/etc/udev/rules.d/99-power-profile-guard.rules"

ACTION="install"
DRY_RUN=false

for arg in "$@"; do
    case "$arg" in
        --uninstall) ACTION="uninstall" ;;
        --dry-run)   DRY_RUN=true ;;
        -h|--help)
            echo "Usage: $(basename "$0") [--uninstall] [--dry-run]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

run() {
    if $DRY_RUN; then
        printf '  [dry-run] %s\n' "$*"
    else
        "$@"
    fi
}

if ! $DRY_RUN && [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
    echo "Must run as root (re-run with sudo, or use --dry-run to preview)." >&2
    exit 1
fi

if [[ "$ACTION" == "uninstall" ]]; then
    echo "==> Removing power-profile-guard..."
    run systemctl disable --now power-profile-guard.service || true
    run rm -f "$BIN_DST" "$UNIT_DST" "$RULE_DST"
    run systemctl daemon-reload
    run udevadm control --reload-rules
    echo "==> Uninstalled."
    exit 0
fi

echo "==> Installing power-profile-guard..."
run install -Dm755 "$SCRIPT_DIR/power-profile-guard.sh" "$BIN_DST"
run install -Dm644 "$SCRIPT_DIR/power-profile-guard.service" "$UNIT_DST"
run install -Dm644 "$SCRIPT_DIR/99-power-profile-guard.rules" "$RULE_DST"
if ! $DRY_RUN && command -v restorecon >/dev/null 2>&1; then
    restorecon -F "$BIN_DST" "$UNIT_DST" "$RULE_DST" >/dev/null 2>&1 || true
fi
run systemctl daemon-reload
run systemctl enable power-profile-guard.service
run udevadm control --reload-rules
run systemctl start power-profile-guard.service
echo "==> Done! power-profile-guard is active on battery boot and AC unplug."
