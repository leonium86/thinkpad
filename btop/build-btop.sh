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
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}"
STAMP_FILE="$STATE_DIR/dotfiles-btop-build.stamp"
SRC_DIR="$BUILD_ROOT/btop-$BTOP_VERSION"
DEST_BIN="$HOME/.local/bin/btop"

DRY_RUN=false
FORCE=false
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=true ;;
        --force)   FORCE=true ;;
        -h|--help)
            echo "Usage: $(basename "$0") [--force] [--dry-run]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

for cmd in git make g++ sha256sum; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Missing required build tool: $cmd" >&2
        exit 1
    fi
done

if [ ! -f "$PATCH_FILE" ]; then
    echo "Patch file not found: $PATCH_FILE" >&2
    exit 1
fi

PATCH_HASH="$(sha256sum "$PATCH_FILE" | awk '{print $1}')"
if ! $FORCE && [ -x "$DEST_BIN" ] && [ -f "$STAMP_FILE" ]; then
    BIN_HASH="$(sha256sum "$DEST_BIN" | awk '{print $1}')"
    EXPECTED_STAMP="version=$BTOP_VERSION"$'\n'"patch_sha256=$PATCH_HASH"$'\n'"bin_sha256=$BIN_HASH"
    if [ "$(cat "$STAMP_FILE")" = "$EXPECTED_STAMP" ]; then
        echo "Patched btop ($BTOP_VERSION) is already up to date at $DEST_BIN (use --force to rebuild)."
        exit 0
    fi
fi

if $DRY_RUN; then
    echo "  [dry-run] clone $BTOP_REPO ($BTOP_VERSION) -> $SRC_DIR"
    echo "  [dry-run] apply $PATCH_FILE"
    echo "  [dry-run] make -C $SRC_DIR -j$(nproc)"
    echo "  [dry-run] install -Dm755 $SRC_DIR/bin/btop $DEST_BIN"
    echo "  [dry-run] write stamp -> $STAMP_FILE"
    exit 0
fi

mkdir -p "$BUILD_ROOT" "$STATE_DIR"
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
NEW_BIN_HASH="$(sha256sum "$DEST_BIN" | awk '{print $1}')"
printf "version=%s\npatch_sha256=%s\nbin_sha256=%s\n" "$BTOP_VERSION" "$PATCH_HASH" "$NEW_BIN_HASH" > "$STAMP_FILE"
echo "Installed patched btop to $DEST_BIN"
