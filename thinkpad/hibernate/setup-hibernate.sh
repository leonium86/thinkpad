#!/usr/bin/env bash
set -euo pipefail

# Opt-in Btrfs swapfile hibernation setup for Fedora / ThinkPad.
# Default mode (--keep-s3) enables hibernation (CanHibernate=yes) while keeping
# standard S3 sleep (suspend) for lid close, suspend key, and KDE PowerDevil.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
POLKIT_SRC="$SCRIPT_DIR/10-plasmalogin-no-hibernate.rules"
POLKIT_DST="/etc/polkit-1/rules.d/10-plasmalogin-no-hibernate.rules"
DRACUT_CONF="/etc/dracut.conf.d/resume.conf"
LOGIND_DROPIN="/etc/systemd/logind.conf.d/hibernate.conf"
SLEEP_DROPIN="/etc/systemd/sleep.conf.d/suspend-then-hibernate.conf"
SWAP_DIR="/swap"
SWAP_FILE="$SWAP_DIR/swapfile"

MODE="keep-s3"
SWAP_SIZE="16g"
HIBERNATE_DELAY="1h"
DRY_RUN=false

usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Configure Btrfs swapfile hibernation on Fedora while optionally changing lid/sleep behavior.

Modes (pick at most one):
  --keep-s3                      Enable hibernate; keep S3 suspend as default (default)
  --replace-s3                   Enable hibernate and map lid/suspend key to hibernate
  --suspend-then-hibernate [DUR] Enable hibernate and sleep first, then hibernate after DUR (default: 1h)
  --revert-sleep                 Remove logind/sleep drop-ins and reload logind (keeps hibernate available)

Options:
  --size <SIZE>                  Swapfile size passed to 'btrfs filesystem mkswapfile' (default: 16g)
  --dry-run                      Preview actions without modifying the system or requiring root
  -h, --help                     Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --keep-s3)
            MODE="keep-s3"
            shift
            ;;
        --replace-s3)
            MODE="replace-s3"
            shift
            ;;
        --suspend-then-hibernate)
            MODE="suspend-then-hibernate"
            if [[ $# -ge 2 && "$2" != -* ]]; then
                HIBERNATE_DELAY="$2"
                shift 2
            else
                shift
            fi
            ;;
        --revert-sleep)
            MODE="revert-sleep"
            shift
            ;;
        --size)
            if [[ $# -lt 2 || -z "$2" ]]; then
                echo "Missing value for --size" >&2
                exit 1
            fi
            SWAP_SIZE="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage >&2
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

if [[ "$MODE" == "revert-sleep" ]]; then
    echo "==> Reverting systemd-logind/sleep drop-ins (keeping swapfile & hibernate available)..."
    run rm -f "$LOGIND_DROPIN" "$SLEEP_DROPIN"
    run systemctl reload systemd-logind
    echo "==> Done. Remove ~/.config/powerdevilrc manually (if modified) and run:"
    echo "    systemctl --user restart plasma-powerdevil.service"
    exit 0
fi

for cmd in btrfs findmnt swapon dracut grubby systemctl; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Missing required command: $cmd" >&2
        exit 1
    fi
done

if [[ ! -f "$POLKIT_SRC" ]]; then
    echo "Missing polkit rule file: $POLKIT_SRC" >&2
    exit 1
fi

KVER="$(uname -r)"

echo "==> 1. Btrfs swap subvolume & ${SWAP_SIZE} swapfile ($SWAP_FILE)..."
if [[ ! -d "$SWAP_DIR" ]]; then
    run btrfs subvolume create "$SWAP_DIR"
else
    echo "    $SWAP_DIR already exists; reusing."
fi
if [[ ! -f "$SWAP_FILE" ]]; then
    run btrfs filesystem mkswapfile --size "$SWAP_SIZE" "$SWAP_FILE"
else
    echo "    $SWAP_FILE already exists; reusing."
fi

echo "==> 2. SELinux swapfile_t context..."
if command -v semanage >/dev/null 2>&1; then
    if $DRY_RUN; then
        echo "  [dry-run] semanage fcontext -a/-m -t swapfile_t '/swap(/.*)?'"
        echo "  [dry-run] restorecon -Rv $SWAP_DIR"
    else
        semanage fcontext -a -t swapfile_t '/swap(/.*)?' 2>/dev/null \
            || semanage fcontext -m -t swapfile_t '/swap(/.*)?'
        restorecon -Rv "$SWAP_DIR"
    fi
else
    echo "    semanage not found; skipping SELinux fcontext step."
fi

echo "==> 3. Low-priority /etc/fstab entry (pri=0, preserving zram preference)..."
if grep -qF "$SWAP_FILE " /etc/fstab 2>/dev/null; then
    echo "    $SWAP_FILE already present in /etc/fstab."
elif $DRY_RUN; then
    echo "  [dry-run] append '$SWAP_FILE none swap defaults,pri=0 0 0' to /etc/fstab"
else
    printf '%s none swap defaults,pri=0 0 0\n' "$SWAP_FILE" >> /etc/fstab
fi
if ! swapon --show=NAME --noheadings 2>/dev/null | grep -qxF "$SWAP_FILE"; then
    run swapon --priority 0 "$SWAP_FILE"
else
    echo "    $SWAP_FILE is already active."
fi

echo "==> 4. Computing Btrfs resume UUID and physical offset..."
if $DRY_RUN; then
    RESUME_UUID="<swapfile-fs-uuid>"
    RESUME_OFFSET="<swapfile-physical-offset>"
    echo "  [dry-run] findmnt -no UUID -T $SWAP_FILE"
    echo "  [dry-run] btrfs inspect-internal map-swapfile -r $SWAP_FILE"
else
    RESUME_UUID="$(findmnt -no UUID -T "$SWAP_FILE")"
    RESUME_OFFSET="$(btrfs inspect-internal map-swapfile -r "$SWAP_FILE")"
fi
echo "    resume=UUID=${RESUME_UUID} resume_offset=${RESUME_OFFSET}"

echo "==> 5. Adding dracut resume module and rebuilding initramfs (${KVER})..."
write_file_root "$DRACUT_CONF" 0644 <<'EOF'
add_dracutmodules+=" resume "
EOF
run dracut -f --kver "$KVER"

echo "==> 6. Updating kernel command line via grubby..."
run grubby --update-kernel=ALL --remove-args="resume resume_offset"
run grubby --update-kernel=ALL --args="resume=UUID=${RESUME_UUID} resume_offset=${RESUME_OFFSET}"

echo "==> 7. Installing plasmalogin polkit rule (hides Hibernate on login screen only)..."
write_file_root "$POLKIT_DST" 0644 < "$POLKIT_SRC"

echo "==> 8. Applying sleep mode: ${MODE}..."
case "$MODE" in
    keep-s3)
        if [[ -f "$LOGIND_DROPIN" || -f "$SLEEP_DROPIN" ]]; then
            run rm -f "$LOGIND_DROPIN" "$SLEEP_DROPIN"
        fi
        echo "    Keeping standard S3 sleep (suspend) defaults; Hibernate stays available manually."
        ;;
    replace-s3)
        run rm -f "$SLEEP_DROPIN"
        write_file_root "$LOGIND_DROPIN" 0644 <<'EOF'
[Login]
HandleLidSwitch=hibernate
HandleLidSwitchExternalPower=hibernate
HandleLidSwitchDocked=ignore
HandleSuspendKey=hibernate
HandleSuspendKeyLongPress=hibernate
HandleHibernateKey=hibernate
EOF
        echo "    Note: In KDE Plasma 6, also set LidAction=2 and AutoSuspendAction=2 in ~/.config/powerdevilrc if desired."
        ;;
    suspend-then-hibernate)
        write_file_root "$SLEEP_DROPIN" 0644 <<EOF
[Sleep]
HibernateDelaySec=${HIBERNATE_DELAY}
EOF
        write_file_root "$LOGIND_DROPIN" 0644 <<'EOF'
[Login]
HandleLidSwitch=suspend-then-hibernate
HandleLidSwitchExternalPower=suspend-then-hibernate
HandleLidSwitchDocked=ignore
HandleSuspendKey=suspend-then-hibernate
HandleSuspendKeyLongPress=hibernate
HandleHibernateKey=hibernate
EOF
        echo "    Configured suspend-then-hibernate (HibernateDelaySec=${HIBERNATE_DELAY})."
        ;;
esac

echo "==> 9. Reloading systemd-logind..."
run systemctl daemon-reload
run systemctl reload systemd-logind

if ! $DRY_RUN; then
    echo "    CanHibernate: $(busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanHibernate 2>&1 || true)"
fi
echo "==> Done! Reboot once after initial setup so the kernel loads resume= / resume_offset=."
