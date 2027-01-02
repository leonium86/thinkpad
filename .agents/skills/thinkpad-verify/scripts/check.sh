#!/usr/bin/env bash
set -euo pipefail

CI_MODE=false
for arg in "$@"; do
    case "$arg" in
        --ci) CI_MODE=true ;;
        -h|--help)
            echo "Usage: $(basename "$0") [--ci]"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
cd "$REPO"

FAIL=0

echo "=== SYNTAX ==="
for f in $(git ls-files '*.sh'); do
    bash -n "$f" || { echo "FAIL bash -n: $f"; FAIL=1; }
done
for f in $(git ls-files '*.py'); do
    python3 -m py_compile "$f" || { echo "FAIL py_compile: $f"; FAIL=1; }
done
if command -v fish >/dev/null 2>&1; then
    for f in $(git ls-files '*.fish'); do
        fish -n "$f" || { echo "FAIL fish -n: $f"; FAIL=1; }
    done
    echo "OK (bash, python, fish)"
else
    echo "OK (bash, python; fish not installed)"
fi

echo "=== FANCONTROL TESTS ==="
if python3 -m unittest discover -s thinkpad/fancontrol/tests >/tmp/tf_tests.$$ 2>&1; then
    tail -n 1 /tmp/tf_tests.$$
else
    cat /tmp/tf_tests.$$
    FAIL=1
fi
rm -f /tmp/tf_tests.$$

echo "=== PALETTES ==="
python3 - <<'PY' || FAIL=1
import colorsys, pathlib, re, sys

REQ = [
    "THEME_ID", "THEME_NAME", "THEME_SUBTITLE",
    "BG", "BG_DARK", "SURFACE", "SEL", "FG", "FG_BRIGHT", "MUTED", "DIM",
    "PRIMARY", "SECONDARY", "TERTIARY", "OK", "WARN", "ERR",
    *[f"C{i}" for i in range(16)],
    "GRAD_A", "GRAD_B", "GRAD_C", "GRAD_ALT_A", "GRAD_ALT_B", "GRAD_ALT_C",
]
HEX_KEYS = REQ[3:]
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))

def lum(h):
    def ch(v): return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def hue(h):
    return colorsys.rgb_to_hsv(*rgb(h))[0] * 360.0

ok = True
hues = []
for p in sorted(pathlib.Path("themes/palettes").glob("*.env")):
    kv = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip().strip('"').strip("'")
    missing = [k for k in REQ if not kv.get(k)]
    bad_hex = [k for k in HEX_KEYS if kv.get(k) and not HEX_RE.match(kv[k])]
    if missing or bad_hex:
        print(f"FAIL {p.stem}: missing={missing} bad_hex={bad_hex}")
        ok = False
        continue
    dim_bg = contrast(kv["DIM"], kv["BG"])
    fg_bg = contrast(kv["FG"], kv["BG"])
    hues.append((p.stem, hue(kv["PRIMARY"])))
    if dim_bg < 2.0 or fg_bg < 12.0:
        print(f"FAIL {p.stem}: DIM/BG={dim_bg:.2f} FG/BG={fg_bg:.2f}")
        ok = False

if len(hues) >= 2:
    hues_sorted = sorted(hues, key=lambda x: x[1])
    min_sep, pair = 360.0, ("", "")
    for i in range(len(hues_sorted)):
        n1, h1 = hues_sorted[i]
        n2, h2 = hues_sorted[(i + 1) % len(hues_sorted)]
        sep = (h2 - h1) % 360.0
        if sep < min_sep:
            min_sep, pair = sep, (n1, n2)
    if min_sep < 25.0:
        print(f"FAIL hue separation: {min_sep:.1f}° ({pair[0]} vs {pair[1]})")
        ok = False
    else:
        print(f"OK ({len(hues)} palettes, min hue sep {min_sep:.1f}° {pair[0]}/{pair[1]})")
if not ok:
    sys.exit(1)
PY

echo "=== PALETTE GALLERY ==="
if [ -f themes/generate-palette-gallery.py ]; then
    python3 themes/generate-palette-gallery.py --check || FAIL=1
fi

echo "=== SECRET SCAN ==="
SECRET_RE='(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9]{20,}|-----BEGIN (RSA|OPENSSH|EC|PGP|PRIVATE) KEY|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})'
if git grep -nIE "$SECRET_RE" -- ':!.agents/skills/thinkpad-verify/scripts/check.sh'; then
    echo "FAIL: potential secret detected in tracked files"
    FAIL=1
else
    echo "OK (no secret patterns in tracked files)"
fi

if $CI_MODE; then
    echo "=== CI MODE: SKIPPING LIVE SYSTEM CHECKS ==="
    exit "$FAIL"
fi

echo "=== KDE DRY-RUN ==="
if [ -x kde/setup-kde.sh ]; then
    kde/setup-kde.sh --dry-run 2>&1 | grep -E 'Merging managed|tray icon|Installing' | head -n 5 || true
fi

echo "=== LIVE SERVICES & DRIFT ==="
printf "hololive-tray-tint: %s\n" "$(systemctl --user is-active hololive-tray-tint.service 2>/dev/null || echo inactive)"
if [ -f "$HOME/.config/rclone/rclone.conf" ]; then
    printf "rclone-gdrive: %s\n" "$(systemctl --user is-active rclone-gdrive.service 2>/dev/null || echo inactive)"
else
    echo "rclone-gdrive: not configured (no rclone.conf)"
fi
printf "active-theme: %s\n" "$(cat "$HOME/.config/dotfiles-theme/current" 2>/dev/null || echo unknown)"
if [ -f "$HOME/.local/state/dotfiles-btop-build.stamp" ] && [ -x "$HOME/.local/bin/btop" ] && [ -f btop/patches/dual-battery.patch ]; then
    btop_patch_sha="$(sha256sum btop/patches/dual-battery.patch | awk '{print $1}')"
    btop_bin_sha="$(sha256sum "$HOME/.local/bin/btop" | awk '{print $1}')"
    btop_ver="$(sed -n 's/^BTOP_VERSION="\([^"]*\)"/\1/p' btop/build-btop.sh)"
    expected_stamp="version=${btop_ver}"$'\n'"patch_sha256=${btop_patch_sha}"$'\n'"bin_sha256=${btop_bin_sha}"
    if [ "$(cat "$HOME/.local/state/dotfiles-btop-build.stamp")" = "$expected_stamp" ]; then
        echo "btop patch ($btop_ver): MATCH"
    else
        echo "btop patch ($btop_ver): STALE (run ./btop/build-btop.sh)"
    fi
elif [ -x "$HOME/.local/bin/btop" ]; then
    echo "btop patch: UNKNOWN (missing stamp)"
else
    echo "btop patch: not built"
fi
if command -v busctl >/dev/null 2>&1; then
    can_hib="$(busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanHibernate 2>/dev/null | awk -F'"' '{print $2}' || echo unknown)"
    lid_act="$(busctl get-property org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager HandleLidSwitch 2>/dev/null | awk -F'"' '{print $2}' || echo unknown)"
    printf "sleep/hibernate: lid=%s, CanHibernate=%s\n" "$lid_act" "$can_hib"
    pp_act="$(busctl get-property org.freedesktop.UPower.PowerProfiles /org/freedesktop/UPower/PowerProfiles org.freedesktop.UPower.PowerProfiles ActiveProfile 2>/dev/null | awk -F'"' '{print $2}' || echo unknown)"
    ac_on="unknown"
    for ps in /sys/class/power_supply/*; do
        if [ -r "$ps/type" ] && [ -r "$ps/online" ] && [ "$(cat "$ps/type")" = "Mains" ]; then
            ac_on="$(cat "$ps/online")"
            [ "$ac_on" = "1" ] && break
        fi
    done
    if [ "$ac_on" = "0" ] && [ "$pp_act" = "performance" ]; then
        echo "power-profile: WARNING ($pp_act on battery!)"
    else
        printf "power-profile: %s (AC=%s)\n" "$pp_act" "$ac_on"
    fi
fi
if command -v thinkpad-fanctl >/dev/null 2>&1; then
    thinkpad-fanctl status 2>&1 | grep -E '^(Mode|Fan level|Status):' || true
fi
for f in daemon.py sensors.py; do
    sysf="/usr/local/lib/thinkpad-fancontrol/thinkpad_fancontrol/$f"
    if [ -f "$sysf" ]; then
        if cmp -s "thinkpad/fancontrol/thinkpad_fancontrol/$f" "$sysf"; then
            echo "fancontrol $f: MATCH"
        else
            echo "fancontrol $f: PENDING DEPLOY (sudo ./thinkpad/fancontrol/setup-fancontrol.sh)"
        fi
    fi
done

echo "=== GIT STATUS ==="
git status -s -b

exit "$FAIL"
