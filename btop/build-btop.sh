#!/usr/bin/env bash
set -euo pipefail

# Build & install patched btop (v1.4.7) into ~/.local/bin/btop with:
# - Combined dual-battery percentage & time remaining in Auto mode (e.g. BAT0 + BAT1)
# - Active battery label (BAT0/BAT1 when a single battery is active, BAT otherwise)
# - Signed total wattage (+X.XXW charging / -X.XXW discharging)
# - Clean top-bar spacing across narrow and wide terminals

BTOP_VERSION="v1.4.7"
BTOP_REPO="https://github.com/aristocratos/btop.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH_FILE="$SCRIPT_DIR/patches/dual-battery.patch"
BUILD_ROOT="${XDG_CACHE_HOME:-$HOME/.cache}/dotfiles-btop-build"
SRC_DIR="$BUILD_ROOT/btop-$BTOP_VERSION"
DEST_BIN="$HOME/.local/bin/btop"

DRY_RUN=false
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=true ;;
        -h|--help)
            echo "Usage: $(basename "$0") [--dry-run]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

for cmd in git make g++; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Missing required build tool: $cmd" >&2
        exit 1
    fi
done

if [ ! -f "$PATCH_FILE" ]; then
    echo "Patch file not found: $PATCH_FILE" >&2
    exit 1
fi

if $DRY_RUN; then
    echo "  [dry-run] clone $BTOP_REPO ($BTOP_VERSION) -> $SRC_DIR"
    echo "  [dry-run] apply $PATCH_FILE"
    echo "  [dry-run] make -C $SRC_DIR -j$(nproc)"
    echo "  [dry-run] install -Dm755 $SRC_DIR/bin/btop $DEST_BIN"
    exit 0
fi

mkdir -p "$BUILD_ROOT"
if [ ! -d "$SRC_DIR/.git" ]; then
    rm -rf "$SRC_DIR"
    git clone --depth 1 --branch "$BTOP_VERSION" "$BTOP_REPO" "$SRC_DIR"
else
    git -C "$SRC_DIR" reset --hard HEAD >/dev/null
    git -C "$SRC_DIR" clean -fd >/dev/null
fi

git -C "$SRC_DIR" apply "$PATCH_FILE"
make -C "$SRC_DIR" -j"$(nproc)"
install -Dm755 "$SRC_DIR/bin/btop" "$DEST_BIN"
echo "Installed patched btop to $DEST_BIN"
