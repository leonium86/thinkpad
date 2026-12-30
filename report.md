# Dotfiles Engineering Diary (`report.md`)

> **Rule for future sessions:** Every change made to this repo gets a new dated entry at the **top** of this file with: what changed, why, root cause (if a bug), how it was verified, and any gotchas to remember. Think of this as the repo's memory so nothing gets forgotten or re-broken.

---

## 2026-12-31 (b) — Add `thinkpad-verify` Workspace Skill

**Base commit:** `240c5ca` (`main`)  
**What changed:** Added [`.agents/skills/thinkpad-verify/SKILL.md`](.agents/skills/thinkpad-verify/SKILL.md) and [`scripts/check.sh`](.agents/skills/thinkpad-verify/scripts/check.sh).

### Why
- Replaces repeated multi-command verification runs with a single compact script covering syntax (`bash -n`, `py_compile`, `fish -n`), `thinkpad/fancontrol` unit tests, Hololive palette key/hex/contrast/hue invariants, `kde/setup-kde.sh --dry-run`, live `hololive-tray-tint.service` / `thinkpad-fanctl` status, and system `fancontrol` deploy drift.
- Uses Antigravity progressive disclosure so it adds minimal token overhead when unrelated to `~/thinkpad`.

### Verification
- Ran `bash .agents/skills/thinkpad-verify/scripts/check.sh` — passed (`bash/python/fish` syntax OK, `fancontrol` tests OK, 8 palettes OK with min hue sep `26.5°`, `hololive-tray-tint: active`, `active-theme: pekora`, `Mode: auto`, and accurately flagged pending root deploy for `daemon.py`/`sensors.py`).

### Companion Machine-Local Skills (outside repo)
- `~/.gemini/config/skills/resume-task/` (`SKILL.md` + `scripts/resume.py`): single-command compact recovery of the previous conversation, interrupted task logs, and `~/thinkpad` git state.
- `~/.gemini/config/skills/steam-flatpak-triage/SKILL.md`: exact Flatpak Steam paths, backup rules, `~/Games` override, and `GE-Proton (Flatpak)` notes.

---

## 2026-12-31 — Repo Audit Fixes: `setup-kde.sh`, `hololive-tray-tint`, `fancontrol`, `apply-theme.sh`, `btop`, Palettes & Docs

**Base commit:** `4b1a316` (`main`)  
**Scope:** Resolved every bug and improvement surfaced by the full repository/live-state scan (except Google Drive `rclone`, deferred by user; fan returned to EC `auto` by user prior to fixes).

### Changes & Root Causes
1. **`kde/setup-kde.sh` (`--save` bug, service restart, `[Xwayland]` drift, package name):**
   - `do_save()` had a copy-paste bug: it called `install_file_if_changed` and `systemctl --user enable --now hololive-tray-tint.service` (mutating live files) instead of copying `~/.local/bin/hololive-tray-tint` and `~/.config/systemd/user/hololive-tray-tint.service` back into `kde/tray-tint/`. Fixed to snapshot live files into the repo.
   - `do_install()` now tracks whether the `hololive-tray-tint` script or unit file changed and restarts `hololive-tray-tint.service` when already active (`enable --now` alone is a no-op).
   - Removed `[Xwayland]` from `managed_sections` in `apply_kwin_settings()` so live per-display `Scale=0.9` isn't clobbered by repo `Scale=1`.
   - Switched `gcc-g++` to canonical `gcc-c++` in `kde/setup-kde.sh` and `kde/README.md`.
2. **`kde/tray-tint/hololive-tray-tint.py` (D-Bus introspection spam, transient failures, Plasma disabled-ID tracking, portability):**
   - Passed `introspect=False` to all 7 `get_object()` calls to eliminate `ERROR:dbus.proxies:Introspect error ... ServiceUnknown` noise in `journalctl` when transient tray items exit.
   - Removed dead `if False` ternary in `MirroredSNI.__init__()`.
   - Added `_MISSING` sentinel in `_on_new_icon()`, `_on_new_attention_icon()`, and `_on_new_overlay_icon()` so transient `safe_get_prop` failures keep the existing cached pixmap instead of wiping it with `[]` (and `_on_new_icon()` skips emitting empty updates).
   - Updated `plasma_get_disabled_ids()` to return `(set[str], bool)` using `ast.literal_eval()` (with quoted fallback regex) so IDs containing `'` parse safely and query failures are distinguishable from an empty list.
   - Tracked `self._hidden_ids` and refreshed `self.orig_disabled` on `_sync_plasma_hidden()` and `shutdown()` so tray visibility changes made in Plasma settings while the proxy runs are preserved (and avoided redundant double `plasma_set_disabled_ids()` / temp state write in `shutdown()`).
   - Added `DOTFILES_DIR` env override to `find_palettes_dir()`.
3. **`thinkpad/fancontrol/` (`65535` RPM sentinel & deprecated GLib signal helper):**
   - Filtered `INVALID_FAN_RPM_SENTINEL = 0xFFFF` in `sensors.py` (`read_fan_state()` and `read_thermals()`) and `daemon.py` so `thinkpad_acpi`'s invalid tach sentinel falls back to `hwmon_fan_rpm` / `0` instead of reporting `65535 RPM`.
   - Switched `GLib.unix_signal_add` to `GLibUnix.signal_add` (with `GLib.unix_signal_add` fallback) to silence `PyGIDeprecationWarning`.
   - Added `test_invalid_rpm_sentinel_ignored` in `thinkpad/fancontrol/tests/test_fancontrol.py`.
4. **`themes/apply-theme.sh` (complete palette validation):**
   - Extended `validate_palette()` to require and hex-validate `C0..C15` and `GRAD_ALT_A/B/C` (all referenced under `set -u` in `generate_configs()`).
5. **`install.sh` (C++ build tools for patched `btop`):**
   - Added `gcc-c++`/`make` (`dnf`/`zypper`), `gcc`/`make` (`pacman`), and `g++`/`make` (`apt`) to `install_packages()` so `btop/build-btop.sh` doesn't silently fall back to unpatched distro `btop` on fresh installs.
6. **`btop/build-btop.sh` & `btop/patches/dual-battery.patch`:**
   - Added incremental stamp tracking (`$XDG_STATE_HOME/dotfiles-btop-build.stamp` storing version, patch SHA-256, and binary SHA-256) with `--force` to skip unnecessary rebuilds; added `sha256sum` to required tool check.
   - Increased narrow-width `clock_str` reservation at `Term::width >= 112` from `25` to `36` columns to fit a full dual-battery readout.
7. **Palette contrast & hue polish (`themes/palettes/{calli,ina,kronii,suisei}.env`):**
   - Nudged `calli` `DIM`/`C8` (`#59363c` → `#613d43`, `DIM/BG` `1.90` → `2.12`) and `ina` `DIM`/`C8` (`#4d3a6b` → `#533f73`, `DIM/BG` `1.97` → `2.15`) above `2.0`.
   - Nudged `kronii` `PRIMARY`/`WARN`/`C3` (`#f5d042` → `#f5dc42`) and `suisei` `PRIMARY`/`C4`/`GRAD_B` (`#3b9eff` → `#3b94ff`) so minimum primary hue separation exceeds `25°` (`26.5°` between `kronii` and `pekora`).
8. **`fish/config.fish` (portability):**
   - Respected `DOTFILES_DIR` (defaulting to `$HOME/thinkpad`) in the interactive `theme` wrapper using `--inherit-variable _dotfiles_dir`.
9. **`report.md` (compiled notes cleanup):**
   - Removed stale `kwin_active_glow` / Breeze shadow glow reference and updated Git identity status (`~/.gitconfig.local` configured for `leonium86`).

### Verification
- Syntax checks: all `*.sh` (`bash -n`), `*.py` (`py_compile`), and `*.fish` (`fish -n`) passed.
- Unit tests: `python3 -m unittest discover -s thinkpad/fancontrol/tests -v` — **10/10 OK**.
- `themes/apply-theme.sh`: all 8 palettes pass `--dry-run`; `validate_palette()` rejects missing `C15` and `GRAD_ALT_C` (`rc=1`); contrast & hue invariants verified (`DIM/BG ≥ 2.07`, `FG/BG 15.81–16.65`, min hue separation `26.5°`).
- `hololive-tray-tint.service`: installed to `~/.local/bin/hololive-tray-tint`, restarted cleanly, mirrored `discord_status_icon_1 -> #ff7a1a` with no errors; `plasma_get_disabled_ids` verified live (`({'discord_status_icon_1'}, True)`).
- `btop/build-btop.sh`: rebuilt `btop v1.4.7` cleanly (29s), installed to `~/.local/bin/btop`, wrote stamp to `~/.local/state/dotfiles-btop-build.stamp`, and confirmed second run skips (`already up to date`).
- `./kde/setup-kde.sh --dry-run` verified cleanly; `fish` interactive `theme` function and custom `DOTFILES_DIR` verified.
- `thinkpad-fanctl status`: confirmed `Mode: auto` (standard ThinkPad EC auto control active).

### Gotchas / Pending Root Deploy
- **System `thinkpad_fancontrol` copy not yet redeployed** (no passwordless `sudo`): `/usr/local/lib/thinkpad-fancontrol/thinkpad_fancontrol/{daemon.py,sensors.py}` still hold the previous version. Run `sudo ./thinkpad/fancontrol/setup-fancontrol.sh` to deploy the `0xFFFF` sentinel filter and `GLibUnix.signal_add` fix to the running root daemon.
- `drkonqi-coredump-pickup.service` (OS/KDE unit, outside this repo) has timed out across boots and was intentionally left alone.

---

## 2026-12-28 (d) — Show `user@host` (`leo@feds`) in Starship Prompt

**Base commit:** `6768ce2` (`main`)  
**What changed:** Updated `[username]` and `[hostname]` in both [`starship/starship.toml`](starship/starship.toml) and [`themes/apply-theme.sh`](themes/apply-theme.sh) to set `show_always = true` and render `leo@feds ` (with `@` tinted to `$MUTED`, matching Fastfetch's title separator).

### Why
- Starship previously hid `leo` on local terminals (`show_always = false`) while keeping `feds` visible (`ssh_only = false`), displaying only `feds 󰉋 ~`.

### Verification
- `bash -n themes/apply-theme.sh` passed.
- Regenerated `~/.config/dotfiles-theme/starship.toml` via `themes/apply-theme.sh --no-kde-colors --no-wallpaper miko`.
- Verified `STARSHIP_CONFIG=~/.config/dotfiles-theme/starship.toml starship prompt` renders `leo@feds` cleanly.

---

## 2026-12-28 (c) — Show Per-Battery `BAT0`/`BAT1` Labels with Inline Health in Fastfetch

**Base commit:** `b2361b6` (`main`)  
**What changed:** Replaced the generic `battery` module (which hid which battery was `BAT0` vs `BAT1`) and separate `Bat Health` row in [`fastfetch/config.jsonc`](fastfetch/config.jsonc) with two `command` modules (`BAT0` and `BAT1`) styled with the existing `keyColor: "32"` (auto-synced to `$SECONDARY` by `themes/apply-theme.sh`).

### Details
- Format: `<pct>% [Charging|Discharging|Full] (health <h>%, <c> cycles)` — omits `[Not charging]` / `[Unknown]` just like Fastfetch's built-in module.
- Charge percentage is color-coded (green `≥ 50%`, yellow `20–49%`, red `< 20%`); Fastfetch strips ANSI cleanly when `--pipe true`.
- Falls back to `charge_full`/`charge_full_design` if `energy_*` files are absent, and exits `1` when a battery is missing/not present so Fastfetch silently skips it on desktops, VMs, or single-battery laptops.

### Verification
- Regenerated `~/.config/dotfiles-theme/fastfetch.jsonc` via `themes/apply-theme.sh --no-kde-colors --no-wallpaper miko`.
- Verified both `fastfetch -c ~/.config/dotfiles-theme/fastfetch.jsonc --pipe true` and `--pipe false`:
  - `BAT0 󰄾 73% (health 79%, 952 cycles)`
  - `BAT1 󰄾 49% [Discharging] (health 83%, 29 cycles)`
- Confirmed truecolor key tinting (`#ffd166`) matches `CPU`/`Memory`/`Storage`.

---

## 2026-12-28 (b) — Patch `btop` for ThinkPad Dual-Battery Combined Stats & Signed Wattage

**Base commit:** `e644d19` (`main`)  
**Issue reported:** On the ThinkPad T480 (`BAT0` internal + `BAT1` external), `btop` 1.4.7 displayed `BAT○ 73% 0.00W` even while the laptop was actively discharging `BAT1` (~9–22 W).

### Root Cause
- Upstream `btop` v1.4.7 `selected_battery = "Auto"` picks the first `type == "Battery"` entry from an `std::unordered_map` (`BAT0`, which was idle with `status=Not charging`, `power_now=0`, `73%`) and ignores `BAT1` (`Discharging`, `54–56%`, `9–22 W`).
- Upstream `btop` also omits `+`/`-` signs on battery wattage and miscalculates top-bar width/spacing when `str_time` or the 10-block meter is shown on narrow terminals.

### What Changed
- **[`btop/patches/dual-battery.patch`](btop/patches/dual-battery.patch)** (against upstream `aristocratos/btop` `v1.4.7`):
  - `src/linux/btop_collect.cpp`: When `selected_battery == "Auto"` and multiple `Battery` devices exist, sums `energy_now`/`energy_full` (converting `charge * voltage` to µWh when needed) for energy-weighted combined percentage, sums signed power (`+` charging / `-` discharging), computes combined time remaining, and tags `status` with the single active battery name (`discharging:BAT1` / `charging:BAT0`, falling back to `BAT` when multiple or none are active). Keeps `watts` as non-negative magnitude (preserving `-1` sentinel for unavailable). Single-battery / explicit `selected_battery` modes still work and preserve signs.
  - `src/btop_draw.cpp`: Parses `state:label` from `status`, prefixes wattage with `+` (charging) / `-` (discharging) when `> 0`, prints the active label (`BAT0`/`BAT1`/`BAT`), fixes the missing space accounting in `bat_text_len` + adds a crisp `┌─┐` spacer before `- 2000ms +`, and adjusts thresholds (hide time below `88` cols, hide 10-block meter below `112` cols, match clock truncation threshold).
- **[`btop/build-btop.sh`](btop/build-btop.sh):** Reproducible user-space builder that clones `btop` `v1.4.7` into `${XDG_CACHE_HOME:-$HOME/.cache}/dotfiles-btop-build/`, applies `dual-battery.patch`, builds with `make -j$(nproc)` (zero `sudo`), and installs to `~/.local/bin/btop` (which precedes `/usr/bin/btop` in both Fish and `systemd --user` `PATH` for `Ctrl+Shift+Esc`).
- **[`install.sh`](install.sh) & [`README.md`](README.md):** Wired `btop/build-btop.sh` into `install.sh` (non-fatal fallback to distro `btop`) and updated documentation.

### Verification
- Built cleanly with `g++ 16.2.1` (`-std=c++23 -Wall -Wextra -pedantic`, zero errors/warnings) and installed to `~/.local/bin/btop` (`btop 1.4.7+6e39144`).
- `which -a btop` in Fish resolves `~/.local/bin/btop` first; `systemctl --user show-environment` confirms `/home/leo/.local/bin` precedes `/usr/bin`.
- Verified rendered top bar in a real PTY across `80x28`, `96x28`, `100x28`, and `120x28` — zero overlap, crisp `┌─┐` divider, live sysfs match (`BAT1▼ 59% 01:35 -21.87W`).
- `bash -n install.sh btop/build-btop.sh` and `./btop/build-btop.sh --dry-run` passed.

---

## 2026-12-28 — Make OpenCode `PATH` Entry Portable in `fish/config.fish`

**Base commit:** `359f6be` (`main`)  
**What changed:** Moved the OpenCode installer's hardcoded `fish_add_path /home/leo/.opencode/bin` from the bottom of [`fish/config.fish`](fish/config.fish) into the portable user bin line in Section 1 (`fish_add_path -g ~/.local/bin ~/bin ~/.opencode/bin`).

### Why
- Keeps `opencode` callable directly from Fish while removing the machine-specific `/home/leo` path.

### Verification
- `fish -n fish/config.fish` passed.
- Verified `fish -c 'source ~/thinkpad/fish/config.fish; which opencode'` resolves to `/home/leo/.opencode/bin/opencode`.

---

## 2026-12-27 (j) — Remove Active-Window Border Glow (`kwin_active_glow` & Breeze Shadow Glow)

**Base commit:** `4290c08` (`main`)  
**Why:** After repeated visual issues with `kwin_active_glow` (0-vertex draw, `0.9x` fractional-scale double Y-flip, unflipped `glScissor` clipping, clipped outer glow, and `xwaylandvideobridge` ghost border), the user requested removing the border glow entirely.

### What Changed
- **Deleted plugin & build output:** Removed `kde/kwin-effects/active-glow/` (and empty `kde/kwin-effects/` parent directory) and removed `kde/kwin-effects/active-glow/build/` from [`.gitignore`](.gitignore).
- **Cleaned repo configs & scripts:**
  - [`kde/config/kwinrc`](kde/config/kwinrc): removed `[Effect-activeglow]` and `[Plugins] kwin_active_glowEnabled=true` (kept `diminactiveEnabled=false` and `window-gapsEnabled=true`).
  - [`kde/setup-kde.sh`](kde/setup-kde.sh): removed `ACTIVE_GLOW_SRC`, `install_active_glow()`, its call site, and `[Effect-activeglow]` from managed `kwinrc` merge sections.
  - [`themes/apply-theme.sh`](themes/apply-theme.sh): removed `kwinrc [Effect-activeglow]` syncing and Breeze shadow glow overrides (`ShadowColor`, `ShadowSize=ShadowLarge`, `ShadowStrength=180`), keeping `OutlineEnabled=true`, `RoundedCorners=true`, and `frameContrast=0.38`.
  - [`kde/README.md`](kde/README.md) & [`themes/README.md`](themes/README.md): removed `kwin-effects/active-glow` and border/shadow glow documentation.
- **Live cleanup:**
  - Deleted `[Effect-activeglow]` keys and `kwin_active_glowEnabled` from `~/.config/kwinrc`, and `ShadowColor`/`ShadowSize`/`ShadowStrength` from `~/.config/breezerc`.
  - Unloaded `kwin_active_glow` live via `org.kde.kwin.Effects.unloadEffect` and called `org.kde.KWin.reconfigure`.
  - Removed `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so` via `pkexec rm -f`.

### Verification
- `bash -n kde/setup-kde.sh themes/apply-theme.sh` passed.
- `git grep -iE 'active[-_]?glow|kwin-effects' -- ':!report.md'` returned no matches.
- Live KWin state: `isEffectLoaded kwin_active_glow` → `(false,)`; `isScriptLoaded window-gaps` → `(true,)`; `hololive-tray-tint.service` → `active`.
- `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so` no longer exists.
- `~/.config/breezerc` has only `OutlineEnabled=true` and `RoundedCorners=true`; `~/.config/kwinrc` has no `[Effect-activeglow]` or `kwin_active_glowEnabled`.

### Notes / Gotchas
- `diminactiveEnabled` remains `false` (re-enable if inactive-window dimming is ever desired again).
- `window-gaps` and `hololive-tray-tint` were left untouched.

---

## 2026-12-27 (i) — Fix `kwin_active_glow` Scissor Y-Flip, Clipped Outer Glow & `xwaylandvideobridge` Ghost Border

**Base commit:** `a31463b` (`main`)  
**Issues reported:** After logging in with `a31463b`, the active window border was:
1. Missing the entire top edge on Kitty, with left/right borders cut off at `y=34` (instead of `y=7`) and glow visible only below the bottom edge (`y=733..740`).
2. Showing a floating pink rounded rectangle border on the bare desktop (`640×360`), also missing its top edge (only two tiny corner ticks visible) with a bright bottom edge.

### Root Causes (verified pixel-by-pixel from both screenshots & live KWin state)
1. **Unflipped `glScissor` in `GLVertexBuffer::render(deviceRegion, GL_TRIANGLES, true)`:**
   - `viewport.mapToDeviceCoordinates()` + `viewport.projectionMatrix()` fixed the border geometry itself (Kitty's bottom border landed at exact `y=733`, matching `7.2 + 726 = 733.2`).
   - However, `vbo->render(deviceRegion, GL_TRIANGLES, true)` did **not** Y-flip top-down `deviceRegion` Y coordinates against the OpenGL bottom-up framebuffer (`H = 768`):
     - For Kitty (`device.y ∈ [7, 733]`), scissor clipped to screen **`y ∈ [768 - 733, 768 - 7] = [35, 761]`**, erasing the top edge and top 28 px of both vertical borders (measured `V-LINE y=[34, 733]`) while allowing bottom glow down to `y=740`.
     - For the `640×360` ghost (`device.y ∈ [203, 563]`), scissor clipped to **`y ∈ [768 - 563, 768 - 203] = [205, 565]`**, shaving off the top 2 px straight edge and leaving only the two rounded top corners poking into `y >= 205` (`sqrt(7.2² + 5.2²) - 7.2 = +1.68`) plus the full bottom edge.
2. **Outer glow clipped to `w->frameGeometry()` on left/right:**
   - In `paintWindow()`, `deviceRegion` is clipped to the window's painted region (no glow margin for borderless windows like Kitty), so measured outer glow dropped to zero at `x=62` (2 px left) and `x=739` (2 px right) (`R-G = -1` / `-4`), while the bottom leaked through because of the unflipped scissor.
3. **Ghost border on invisible `xwaylandvideobridge`:**
   - Live KWin query confirmed `xwaylandvideobridge` has `normalWindow=true`, `skipTaskbar=true`, `skipPager=true`, `skipSwitcher=true`, `opacity=0`, `frameGeometry=(403.333, 225.556, 711.111, 400)` (`640×360` at `0.9x` scale) — matching Screenshot 1 and the `journalctl` first-paint log exactly. `shouldGlow()` did not filter `isSkipSwitcher()`, `isDeleted()`, `isHidden()`, `opacity <= 0.01`, or `xwaylandvideobridge`.

### What Changed
- **[`kde/kwin-effects/active-glow/activeglow.h`](kde/kwin-effects/active-glow/activeglow.h) & [`activeglow.cpp`](kde/kwin-effects/active-glow/activeglow.cpp):**
  - Replaced `vbo->render(deviceRegion, GL_TRIANGLES, true)` with an explicit `glScissor` loop over `clipRegion.rects()` using OpenGL bottom-up coordinates: `sy = targetH - (cr.y() - scaledRender.y() + renderOffset.y() + cr.height())`.
  - Overrode `paintScreen()` to save the unclipped screen `deviceRegion` (`m_screenDeviceRegion`) for the current paint pass and intersected it with the window's padded `outerBounds` inside `paintWindow()`, preserving proper z-order (drawn right after `w`) and preventing partial-repaint overdraw without clipping outer glow to `frameGeometry()`.
  - Tightened `shouldGlow()` to reject `isDeleted()`, `isHidden()`, `isSkipSwitcher()`, `opacity() <= 0.01`, and `xwaylandvideobridge` (plus `data.opacity() <= 0.01` in `paintWindow()`).
  - Expanded the one-shot `qInfo()` log with `cls`, `renderTargetSize`, `renderOffset`, `screenRegionBounds`, and `clipBounds`.

### Verification
- Built cleanly with zero warnings/errors (`260856` bytes).
- Installed via `pkexec cmake --install` to `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so`.
- **Gotcha:** `QPluginLoader` never calls `dlclose()` inside `kwin_wayland`, so **log out and back in** once to load the updated `.so`.

---

## 2026-12-27 (h) — Fix `kwin_active_glow` Double Y-Flip & Ring Damage Flickering

**Base commit:** `e8e389e` (`main`)  
**Issues reported:** After logging in with the updated plugin, the active-window border was shifted ~27 px downward (top edge cutting across `leo@feds` inside Kitty, bottom edge clipped behind the panel while left/right edges matched) and flickering.

### Root Causes
1. **Double Y-flip (27.6 px downward shift):** `paintWindow()` fed `viewport.mapToRenderTarget(w->frameGeometry())` into `viewport.projectionMatrix()`. On KWin 6, `RenderViewport::projectionMatrix()` already applies the render target transform + `ortho(scaledRenderRect)` and expects top-down **device** coordinates (`mapToDeviceCoordinates()`), whereas `mapToRenderTarget()` also subtracts `scaledRenderRect.topLeft()` and Y-flips for OpenGL render targets. Verified directly from `journalctl` on `eDP-1` (`1366x768`, `Scale: 0.9`):
   - First paint logged `logical=(403.333, 225.556, 711.111, 400)` → `renderTarget=(363, 205, 640, 360)` where `768 - (203 + 360) = 205`.
   - For Kitty (`frame=[8, 8, 746.67, 806.67]` → scaled `[7.2, 7.2, 672, 726]`), the flip shifted `y` from `7.2` to `34.8` (`+27.6 px`), matching the screenshot exactly (`y=6` window top vs `y=33` border top, width `672 px` exact).
2. **Flickering / erased glow strips:** `ActiveGlowEffect` drew outside `w->frameGeometry()` without overriding `prePaintScreen()`, so partial repaints touching the outer glow band or border (cursor blinks, typing near edges, panel/netspeed updates, wallpaper updates) left stale/clipped glow slices or skipped `paintWindow(w)` entirely.

### What Changed
- **[`kde/kwin-effects/active-glow/activeglow.h`](kde/kwin-effects/active-glow/activeglow.h) & [`activeglow.cpp`](kde/kwin-effects/active-glow/activeglow.cpp):**
  - Replaced `viewport.mapToRenderTarget(w->frameGeometry())` with `viewport.mapToDeviceCoordinates(w->frameGeometry())`.
  - Added `prePaintScreen(ScreenPrePaintData &data)` to expand `data.paint` by the active window's border/glow ring (`outer - inner`) whenever a non-infinite, non-empty damage region intersects that ring (leaving interior cursor blinks untouched).
  - Nudged the SDF border inner edge from `smoothstep(-1.0, 0.0, d)` to `smoothstep(-0.75, 0.25, d)` and restricted glow to `d >= 0.0` so the border hugs the outer edge cleanly without bleeding into terminal content.
  - Guarded `vbo->render(deviceRegion, GL_TRIANGLES, true)` with `!deviceRegion.isEmpty()`.
  - Extended the one-shot `qInfo()` log with `renderRect`, `scaledRenderRect`, `deviceSize`, and `deviceRegionBounds`.

### Verification
- Rebuilt `kwin_active_glow.so` cleanly with zero warnings/errors.
- Installed to `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so` via `pkexec cmake --install`.
- **Gotcha:** As noted in `2026-12-27 (g)`, `QPluginLoader` never calls `dlclose()` inside `kwin_wayland`, so **log out and back in** once to load the updated `.so` in memory.

---

## 2026-12-27 (g) — Fix `kwin_active_glow` Drawing 0 Vertices & Fractional Scale Mismatch

**Base commit:** `082c8b6` (`main`)  
**Issue reported:** Active window border glow was still invisible even though `kwin_active_glow` was loaded in KWin (`Currently Active Effects: blur, kwin_active_glow`).

### Root Causes
1. **0 vertices drawn (primary bug):** `paintWindow()` called `vbo->reset()` (which resets `vertexCount` to `0`) followed by `vbo->map<GLVertex2D>(6)` + `vbo->render(GL_TRIANGLES)` without ever calling `setVertexCount(6)` — so `glDrawArrays(GL_TRIANGLES, 0, 0)` drew literally 0 pixels on every frame with zero GL errors. Confirmed by sampling screenshot pixels around the active Kitty window at both scaled (`0.9x`) and logical (`1.0x`) coordinates.
2. **Coordinate mismatch at fractional scaling (`eDP-1` is `Scale: 0.9`):** `viewport.projectionMatrix()` expects render-target (device) coordinates, whereas `activeglow.cpp` passed logical `w->frameGeometry()` directly (11% oversized/shifted).
3. **GLSL / GL state hygiene:** Leading newline before `#version 300 es` / `#version 140`, implicit vertex attribute location for `position` (dropped unused `texcoord` and added explicit `layout(location = 0)` on GLSL ES 3.00 / GLSL 330 core), missing `GL_DEPTH_TEST`/`GL_CULL_FACE`/`GL_BLEND_SRC/DST` save/restore, missing `data.opacity()` multiplication, missing `deviceRegion` scissor clipping, and no diagnostic logging on shader failure.

### What Changed
- **[`kde/kwin-effects/active-glow/activeglow.cpp`](kde/kwin-effects/active-glow/activeglow.cpp) & [`activeglow.h`](kde/kwin-effects/active-glow/activeglow.h):**
  - Switched VBO upload to `std::array<QVector2D, 6>` + `vbo->setVertices(verts)` (sets data, `VA_Position` layout, and `vertexCount = 6` atomically).
  - Mapped window geometry via `viewport.mapToRenderTarget(w->frameGeometry())` and scaled `borderWidth`, `glowRadius`, and `cornerRadius` by `viewport.scale()`.
  - Removed leading newline before `#version`, upgraded desktop shader to `#version 330 core`, added `layout(location = 0) in vec2 position;`, dropped unused `texcoord`, added `uOpacity` (`data.opacity()`), skipped glow during `PAINT_WINDOW_TRANSFORMED`, and triggered `repaintGlow(m_lastActive)` in the constructor.
  - Saved/restored `GL_BLEND`, `GL_BLEND_SRC/DST` (RGB & Alpha), `GL_DEPTH_TEST`, `GL_CULL_FACE`, and `GL_SCISSOR_TEST`, and clipped to `deviceRegion` when non-infinite via `vbo->render(deviceRegion, GL_TRIANGLES, true)`.
  - Added `qWarning()` on shader compile/link/attrib failure and one-shot `qInfo()` on shader init and first `paintWindow`.

### Verification
- Tested shader compilation & linking standalone on live Mesa Intel UHD 620 OpenGL ES 3.2: `compile=1`, `link=1`, `posLoc=0` (and confirmed old shader actually linked with `posLoc=0, texLoc=-1`, proving `vertexCount == 0` was the real blocker).
- Rebuilt `kwin_active_glow.so` (228K) with zero warnings and installed via `pkexec cmake --install` to `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so`.
- **Gotcha (hot-reload):** `QPluginLoader` never calls `dlclose()` inside `kwin_wayland`, so `unloadEffect` + `loadEffect` reuses the old `.so` in memory (confirmed by absence of the new `qInfo()` line in `journalctl`). **Log out and back in** once to load the updated plugin binary.

---

## 2026-12-27 (f) — Install & Verify `kwin_active_glow` Live

**Base commit:** `1b1b457` (`main`)  
**What changed:** Finished the pending `sudo` install step from `2026-12-27 (e)` — installed `kwin_active_glow.so` via `pkexec cmake --install` and loaded it live in KWin (`org.kde.kwin.Effects.loadEffect kwin_active_glow`). Updated this diary to reflect completion.

### Verification
- `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so` (218K) is installed and persisted.
- KWin reports `kwin_active_glow` loaded (`diminactive` unloaded, only `dimscreen` remains); `window-gaps` script reports `(true,)`.
- `kwinrc` confirms `BorderColor=#ff3b52`, `BorderColor2=#ff9eb5` (`calli`), `kwin_active_glowEnabled=true`, `diminactiveEnabled=false`, `window-gapsEnabled=true`, and `[Tiling]` `padding=8` across all 4 monitor/activity sections.
- `journalctl --user -u plasma-kwin_wayland.service -b` shows zero shader, OpenGL, or plugin errors for `kwin_active_glow`.
- `hololive-tray-tint.service` has been active for 18 h with zero warnings, mirroring `discord_status_icon_1` → `#ff3b52` and hiding the raw white icon via `disabledStatusNotifiers`.

---

## 2026-12-27 (e) — Theme Third-Party Tray Icons, Active Window Border Glow & Window Gaps

**Base commit:** `517c71c` (`main`)  
**Issues reported:**
1. Third-party system tray icons (Discord flatpak sending raw ARGB32 `IconPixmap`, plus future apps) rendered pure white instead of following the active Hololive theme.
2. Inactive windows were desaturated/dimmed (`diminactiveEnabled=true`, `Strength=50`) instead of highlighting the active window with a theme-colored border glow.
3. Tiled/snapped windows sat flush edge-to-edge with no spacing between them.

### What Changed
- **Third-party tray icon theming ([`kde/tray-tint/`](kde/tray-tint/)):**
  - Added `hololive-tray-tint.py` (installed to `~/.local/bin/hololive-tray-tint`) + `hololive-tray-tint.service` (user systemd unit).
  - Watches `org.kde.StatusNotifierWatcher` (Plasma 6.8.4 compiles `org.kde.plasma.systemtray.so` + `libsystemtrayplugin.so` so QML overrides are not possible). For any third-party app with monochrome/light raw `IconPixmap` pixels (Discord now + future apps like Slack, Vesktop, Spotify, Telegram, Steam, etc.), re-tints neutral silhouette pixels to the active theme's `$PRIMARY` while preserving colorful unread badges (e.g. Discord's red dot) and dark cutouts.
  - Publishes a mirror `StatusNotifierItem` forwarding `Activate`, `SecondaryActivate`, `Scroll`, `ContextMenu`, `ToolTip`, and a transparent `com.canonical.dbusmenu` proxy at `/MenuBar`. Hides the original item via `disabledStatusNotifiers` while mirrored and restores it cleanly on exit/`SIGTERM`.
  - Reloads live on `SIGUSR1` (sent by `themes/apply-theme.sh`) and 2 s file polling.
  - **Fix caught during verification:** Moved `_setup_menu_proxy()` before `refresh_all_props()` so `Menu` advertises `/MenuBar` immediately on startup (not `/`), and switched signal setup to `GLibUnix.signal_add` when available to eliminate PyGObject deprecation warnings.
- **Active window border glow ([`kde/kwin-effects/active-glow/`](kde/kwin-effects/active-glow/), [`kde/config/kwinrc`](kde/config/kwinrc), [`themes/apply-theme.sh`](themes/apply-theme.sh)):**
  - Disabled `diminactiveEnabled=false` live and in repo `kwinrc` (unloaded `diminactive` live).
  - Added Breeze shadow glow (`ShadowColor=$PRIMARY`, `ShadowSize=ShadowLarge`, `ShadowStrength=180`) in `themes/apply-theme.sh` (works immediately without `sudo` on SSD windows).
  - Created & compiled `kwin_active_glow.so` (KWin 6.8.4 C++ OpenGL SDF rounded-rect gradient border + soft outer glow for **all** active normal windows, both SSD & CSD/borderless like Kitty, Firefox, Discord). Reads `[Effect-activeglow]` (`BorderColor`, `BorderColor2`, `BorderWidth`, `GlowRadius`, `GlowOpacity`, `CornerRadius`) from `kwinrc` and reloads on `KWin.reconfigure`.
  - **Build fixes caught:** Used individual `KF6Config`/`KF6CoreAddons` + `Qt6::Widgets`, `ADD_LIBRARY(... MODULE)` + `CMAKE_AUTOMOC_MACRO_NAMES` so `qt_plugin_instance` is exported, per-`EffectWindow` signal connections (KWin 6.8.4 moved `windowFrameGeometryChanged`/`windowMaximizedStateChanged`), `!epoxy_is_desktop_gl()`, `(*map)[i]`, and `KDEInstallDirs6` so `cmake --install` targets `/usr/lib64/qt6/plugins/kwin/effects/plugins/`.
- **Window gaps ([`kde/kwin-scripts/window-gaps/`](kde/kwin-scripts/window-gaps/), [`kde/config/kwinrc`](kde/config/kwinrc)):**
  - Added `window-gaps` KWin 6 JS script (`GAP = 8 px`, uniform outer & inner gaps on quick-tiled/snapped windows; keeps full-maximized, fullscreen, floating, and custom-tiled windows clean; skips `win.tile && win.quickTileMode === 0` so quick-tiles still get gaps).
  - Bumped `[Tiling]` `padding` from `4` → `8` in both repo & live `kwinrc`.
- **Installer & docs:** Wired `tray-tint` & `active-glow` into [`kde/setup-kde.sh`](kde/setup-kde.sh), added `kde/kwin-effects/active-glow/build/` to [`.gitignore`](.gitignore), and updated [`kde/README.md`](kde/README.md) & [`themes/README.md`](themes/README.md).

### Verification
- `hololive-tray-tint.service` active and running with **zero** warnings after `GLibUnix` fix; Discord mirror (`hololive_tint_discord_status_icon_1`) exposes `Menu: /MenuBar`, `MenuProxy GetLayout` returns `rev: 2, children: 10`, primary logo pixels re-tinted to exact `calli` `#ff3b52` (`(255, 59, 82)`), unread dot `(240, 71, 71)` preserved, original `discord_status_icon_1` hidden in `disabledStatusNotifiers`.
- `diminactive` unloaded live; `window-gaps` loaded (`isScriptLoaded` → `true`); `padding=8` active.
- `kwin_active_glow.so` compiled cleanly with `qt_plugin_instance` exported and install destination verified as `/usr/lib64/qt6/plugins/kwin/effects/plugins`.
- ~~**Manual step pending (sudo):**~~ Completed in `2026-12-27 (f)` (`kwin_active_glow.so` installed to `/usr/lib64/qt6/plugins/kwin/effects/plugins/kwin_active_glow.so` and loaded live).

---

## 2026-12-27 (d) — Sync Repo `plasmashellrc` to Match Live Panel

**Base commit:** `61ed187` (`main`)  
**Goal:** Match [`kde/config/plasmashellrc`](kde/config/plasmashellrc) to the live floating bottom panel settings on this machine.

### What Changed
- **[`kde/config/plasmashellrc`](kde/config/plasmashellrc):** Updated `panelOpacity=1` (opaque), `panelVisibility=0` (always visible), and `thickness=30` (was `2`, `1`, `34`).
- **[`kde/README.md`](kde/README.md)** and **[`report.md`](report.md) (`Compiled Module Notes`):** Updated panel summary to match (opaque always-visible floating bottom panel, thickness 30).

### Verification
- `diff -u kde/config/plasmashellrc ~/.config/plasmashellrc` is empty.
- `./kde/setup-kde.sh --dry-run` reports `Up to date: /home/leo/.config/plasmashellrc`.

---

## 2026-12-27 (c) — Full Bug Audit, Dry-Run Sweep & Fix 4 Real Bugs

**Base commit:** `d2769cb` (`main`)  
**Goal:** Run full syntax/unit/validation/dry-run checks across the renamed `~/thinkpad` repo, re-verify every historical issue from earlier reports live, and fix any bugs found.

### Bugs Found & Fixed
1. **[`themes/apply-theme.sh`](themes/apply-theme.sh) — Broken `plasma-apply-desktoptheme --list-themes` detection:**
   - **Root cause:** `plasma-apply-desktoptheme --list-themes` prefixes *every* theme with ` * ` and marks the active one with `(current theme for this Plasma session)` at the end. `sed -n 's/^ \* \([^ ]*\).*/\1/p' | head -n 1` always returned `default` instead of `hololive-active`, silently skipping the `default` → `hololive-active` bounce on in-place updates.
   - **Fix:** Match `^ \* \([^ ]*\) (current theme.*$` so it returns the actual active desktop theme (`hololive-active`).
2. **[`install.sh`](install.sh) — `--links-only` still ran `apply_theme()`:**
   - **Root cause:** `--links-only` disabled packages/font/gdrive/libreoffice/shell/KDE/fancontrol, but left `DO_THEME=true`, so it still rewrote `~/.config/dotfiles-theme/`, KDE colors, and wallpapers.
   - **Fix:** Set `DO_THEME=false` inside `--links-only`.
3. **[`install.sh`](install.sh) — Non-interactive / `--dry-run` reset active theme to `fauna`:**
   - **Root cause:** `apply_theme()` hardcoded `fauna` whenever `$DRY_RUN` was true or stdin wasn't a TTY, even when `~/.config/dotfiles-theme/current` was already set (e.g., `kronii`).
   - **Fix:** Read `~/.config/dotfiles-theme/current` first and only fall back to `fauna` when unset.
4. **[`install.sh`](install.sh) — Duplicate KDE theming & double `sudo` prompt:**
   - **Root cause:** `install.sh` ran full `apply_theme()` (setting KDE colors, panel overlay, `AndromedaLauncher`, and desktop/lock/login wallpaper) *before* `kde/setup-kde.sh`, which immediately overwrote `kdeglobals` back to Breeze Dark, restarted `plasmashell`, set wallpapers again, and re-ran `apply-theme.sh --no-wallpaper`.
   - **Fix:** Pass `--no-kde-colors --no-wallpaper` to `apply_theme()` when `DO_KDE=true` so `apply_theme()` generates terminal/dev configs and `current` once, and `setup-kde.sh` handles all KDE state cleanly once (after installing wallpapers and `AndromedaLauncher`).

### Reflection on Earlier Report Issues (Verified Live)
- **Kitty `Ctrl+Alt+T`:** `org.kde.KGlobalAccel.action 201326676` → `['kitty.desktop', '_launch', 'kitty', 'kitty']`. ✅
- **Duplicate Kickoff:** Live panel has 9 widgets (`4:pager`, `5:icontasks`, `6:marginsseparator`, `7:systemtray`, `23:digitalclock`, `24:showdesktop`, `28:thermalmonitor`, `29:netspeedWidget`, `30:AndromedaLauncher`), zero Kickoff. ✅
- **InputActions:** `inputactions config issues` returned empty (clean). ✅
- **Fish & Fastfetch sync:** Zero `theme=default` fallbacks in `fish_config theme dump`; `fastfetch --pipe false` emits 10 truecolor `#f5d042` sequences matching live `kronii`. ✅
- **KDE colors, panel overlay, outline & launcher:** `ColorScheme=Hololive-kronii`, `AccentColor` cleared (empty), `frameContrast=0.38`, `breezerc` `OutlineEnabled=true`/`RoundedCorners=true`, desktop theme `hololive-active`, `AndromedaLauncher` `glow=true g1=#f5d042 g2=#5498ff ind=#f5d042`. ✅
- **`plasmashell` journal:** Zero warnings/errors in the last 2 hours. ✅
- **Fan control:** `thinkpad-fanctl status` shows daemon running, `fan_control=1`, mode `auto`, temps reading cleanly; 9/9 unit tests pass. ✅
- **Non-bug note for user:** Live `~/.config/plasmashellrc` differs from repo baseline (`panelOpacity=1, panelVisibility=0, thickness=30` live vs `panelOpacity=2, panelVisibility=1, thickness=34` in repo). Left untouched — run `./kde/setup-kde.sh --save` if you want to snapshot the live always-visible 30 px panel.

### Verification
- `bash -n` (all 10 scripts + executable bit), `fish -n` (`config.fish` & `theme.fish`), `py_compile`, 9/9 `unittest` OK.
- All JSON/JSONC/XML/XCU/YAML/TOML configs and relative markdown links validated; all 4 plasmoids pass `kpackagetool6 --show`.
- All 8 palettes validated (`#RRGGBB`, required keys, WCAG `P/BG` 5.65–13.00:1, `S/BG` 6.27–13.86:1, `P/SF` 5.25–11.77:1, `FG/BG` 15.81–16.65:1, min hue gap `22.4°`).
- Verified `plasma-apply-desktoptheme --list-themes` regex now returns `hololive-active`.
- Dry-runs passed for `install.sh` (full, `--links-only`, `--no-*`, alias flags), `themes/apply-theme.sh`, `gdrive/setup-gdrive.sh`, `libreoffice/setup-libreoffice.sh`, `kde/setup-kde.sh`, and `thinkpad/fancontrol/setup-fancontrol.sh`.

---

## 2026-12-27 (b) — Remove X270 Extras, Default Full Setup & Rename Repo to `thinkpad`

**Base commit:** `aef0c7c` (`main`)  
**Goal:** Drop X270-specific extras (`bdprochot`, external battery cutoff alert, backlight rule), simplify setup to a single clone-and-run command, and rename both the GitHub repo (`leonium86/dotfiles` → `leonium86/thinkpad`) and local directory (`~/dotfiles` → `~/thinkpad`).

### What Changed
- **Removed `thinkpad/x270/`** (`setup-x270.sh`, `README.md`, `battery-monitor/`, `bdprochot/`, `udev/99-backlight.rules`) and dropped `--with-x270` / `DO_X270` from [`install.sh`](install.sh).
- **Simplified [`install.sh`](install.sh):**
  - Enabled KDE Plasma 6, InputActions, and ThinkPad fan control **by default** (`DO_KDE=true`, `DO_INPUTACTIONS=true`, `DO_FANCONTROL=true`).
  - Added `--no-kde` (also disables InputActions) and `--no-fancontrol` opt-outs; updated `--links-only` to also skip KDE, InputActions, and fan control.
  - Kept `--with-kde`, `--with-inputactions`, `--with-fancontrol`, and `--with-t480` as backwards-compatible aliases.
  - Updated `REPO_URL` (`https://github.com/leonium86/thinkpad.git`) and `DOTFILES_DIR` (`$HOME/thinkpad`).
- **Updated repo path & docs:** [`fish/config.fish`](fish/config.fish) (`$HOME/thinkpad/themes/apply-theme.sh`), [`README.md`](README.md), [`kde/README.md`](kde/README.md), [`thinkpad/README.md`](thinkpad/README.md), [`thinkpad/fancontrol/README.md`](thinkpad/fancontrol/README.md), and the non-dated `Compiled Module Notes` in [`report.md`](report.md).
- **Renamed repo & local machine wiring:**
  - Renamed GitHub repo `leonium86/dotfiles` → `leonium86/thinkpad` via `gh repo rename`.
  - Moved `~/dotfiles` → `~/thinkpad` and updated `origin` remote URL.
  - Re-linked all 11 `~/.config/*` symlinks to `~/thinkpad/...` and updated `~/.gemini/config/AGENTS.md` pointer.
  - Kept runtime paths (`~/.config/dotfiles-theme/`, `~/.local/share/wallpapers/dotfiles/`) unchanged per user choice.

### Verification
- `bash -n install.sh`, `fish -n fish/config.fish`, and `./install.sh --dry-run` verified.
- Confirmed all 11 `~/.config/*` symlinks resolve cleanly under `~/thinkpad/`.
- Confirmed `origin` remote points to `https://github.com/leonium86/thinkpad.git` and pushed cleanly to `main`.

---

## 2026-12-27 — Reconcile Living Doc Drift & Configure Local Git Identity

**Base commit:** `1e1291a` (`main`)  
**Goal:** Align non-dated documentation with the current repo state (leaving historical dated report entries untouched) and configure `~/.gitconfig.local` for `leonium86`.

### What Changed
- **`~/.gitconfig.local` (machine-local, outside git):** Created with `user.name = leonium86` and `user.email = leonium86@users.noreply.github.com` (included by `git/gitconfig`).
- **[`README.md`](README.md):**
  - Added `AGENTS.md` and `report.md` to the Repository Layout tree.
  - Updated `fish/config.fish` description from legacy `"Pine & Teal colors"` to Hololive theme defaults & live `theme` wrapper.
  - Updated `fastfetch/config.jsonc` note, `install.sh` official-release fallback note (`yazi`/`ya`, `starship`, `zoxide`), and the `themes/` Module Guide summary (Fastfetch, KDE color scheme/panel overlay/GTK/Breeze outlines, `AndromedaLauncher` gradients).
- **[`kde/README.md`](kde/README.md):**
  - Fixed `xsettingsd` → `xsettingsd.conf`.
  - Documented that install invokes `themes/apply-theme.sh <active_theme> --no-wallpaper` and `--save` skips `kdeglobals` when the live `ColorScheme` starts with `Hololive-`.
- **[`report.md`](report.md) (`Compiled Module Notes` only):**
  - Updated the non-dated `themes/` and `kde/` summaries to match current generated targets (`fastfetch.jsonc`, `Hololive-<id>.colors`, `hololive-active/` overlay, `--no-kde-colors`, `frameContrast=0.38`, `AndromedaLauncher` gradient sync), palette auto-discovery (`THEME_ORDER` optional for menu position), and `setup-kde.sh` `kdeglobals`/theme-sync behavior.
  - Left all prior dated entries (`2026-12-25` through `2026-12-25 (f)`) and the `Earlier Repository History` table unchanged.
- **Confirmed by user:** `rclone` / Google Drive left as-is (all good).

### Verification
- Verified `git config user.name` (`leonium86`) and `git config user.email` (`leonium86@users.noreply.github.com`) resolve from `~/.gitconfig.local`.
- Cross-checked all edited doc statements against `install.sh`, `themes/apply-theme.sh`, `kde/setup-kde.sh`, and `kde/config/`.
- Note: Left pre-existing uncommitted `# opencode` PATH addition in `fish/config.fish` unstaged and untouched.

---

## 2026-12-25 (f) — Persist Workflow & KDE Guardrails in `AGENTS.md`

**Base commit:** `852b2f3` (`main`)  
**Goal:** Persist the reusable behaviors learned from recent sessions via `/learn` so future sessions follow the completion workflow, theme invariants, and KDE Plasma 6 guardrails automatically.

### What Changed
- **[`AGENTS.md`](AGENTS.md):** Created repo-scoped rule file covering:
  - Always updating `report.md`, committing, and pushing `origin/main` after changes (with `leonium86 <leonium86@users.noreply.github.com>` fallback if git identity is unset).
  - Never committing generated runtime files.
  - Hololive palette invariants (dark-mode only, distinct hue separation, model/wallpaper fidelity, `#RRGGBB` & WCAG checks).
  - Key KDE Plasma 6.8.4 guardrails (`AccentColor` clearing, `hololive-active` overlay + cache flush, `frameContrast`, never editing `appletsrc` while `plasmashell` runs, compiled `Osd.qml`).
- **`~/.gemini/config/AGENTS.md` (machine-local, outside git):** Added a 3-line pointer so sessions launched from `/home/leo` read and follow `~/dotfiles/AGENTS.md` and `~/dotfiles/report.md`.

### Verification
- Checked file sizes (both well under the 24 KB per-file rule cap).
- Confirmed `AGENTS.md` and `report.md` are committed cleanly and pushed to `origin/main`.

---

## 2026-12-25 (e) — Redesign All 8 Hololive Palettes for Pronounced Hue Separation & Model Faithfulness

**Base commit:** `c00bd72` (`main`, uncommitted changes alongside `2026-12-25 (d)`)  
**Issue reported:** Existing themes looked too similar (four dark-navy blues: `suisei`/`gura`/`pekora`/`kronii`; two dark-plum pinks: `calli`/`miko`; teal-heavy `fauna`). Wanted each palette to be more pronounced and unmistakably distinct while staying faithful to each VTuber's official model (and matching the repo's wallpapers).

### What Changed
- Reworked all 8 files in [`themes/palettes/`](themes/palettes/) (`BG`, `BG_DARK`, `SURFACE`, `SEL`, `FG`, `FG_BRIGHT`, `MUTED`, `DIM`, `PRIMARY`, `SECONDARY`, `TERTIARY`, `OK`/`WARN`/`ERR`, ANSI `C0–C15`, `GRAD_*`) so each talent owns a unique slice of the 360° color wheel (minimum primary hue gap **22°**, `pekora` 25° → `kronii` 48°):
  - **`fauna`** (*Deep Forest Moss & Antler Gold*): shifted from cyan-teal to emerald `#52e081` + sunlit moss `#d4e67b` + antler gold `#e8b954` on moss `#0a140e` (140°).
  - **`suisei`** (*Starry Sapphire & Comet Gold*): royal comet blue `#3b9eff` + star gold `#ffd84d` + crimson ribbon `#ff4d6d` on midnight indigo `#080e21` (210°).
  - **`gura`** (*Abyssal Aqua & Sharkfin Coral*): electric aqua `#00e0f5` + coral red `#ff5c77` + foam `#8ff4ff` on deep ocean teal `#06141c` (185°).
  - **`calli`** (*Obsidian Black & Reaper Crimson*): separated from `miko` with cold obsidian `#0e090a` + blood crimson `#ff3b52` + dusty rose hair `#ff9eb5` + scythe gold `#f5c542` (353°).
  - **`ina`** (*Void Ink & Tako Halo Gold*): vivid amethyst `#b96eff` + tako halo amber-gold `#e6b84c` + lavender `#e0b8ff` on void ink purple `#110a1c` (271°).
  - **`miko`** (*Sakura Blossom & Shrine Gold*): warm blossom plum `#1a0d16` + bright sakura pink `#ff6ec7` + suzu bell gold `#ffd166` + vermilion `#ff4757` (323°).
  - **`pekora`** (*Carrot Orange & Bunny Periwinkle*): vivid carrot orange `#ff7a1a` + bunny periwinkle `#7ea6ff` + crimson `#ff4d6d` on midnight blue `#0b0e1e` (25°).
  - **`kronii`** (*Midnight Navy & Clockwork Gold*): Ouro clockwork gold `#f5d042` + sapphire hair `#5498ff` + pale gold `#ffea8f` on jet-midnight navy `#080c17` (48°).
- **[`themes/README.md`](themes/README.md):** Updated the Available Themes subtitle table to match.

### Verification
- Python validation confirmed all required keys and `#RRGGBB` format across all 8 palettes.
- WCAG contrast check passed across every theme (`PRIMARY`/`BG`: 5.65–13.00:1, `SECONDARY`/`BG`: 6.27–13.86:1, `PRIMARY`/`SURFACE`: 5.25–11.77:1, `FG`/`BG`: 15.81–16.65:1, `FG_BRIGHT`/`SEL`: 9.71–14.74:1).
- Cycled all 8 themes live (`--no-wallpaper`) and visually inspected the stacked panel capture (`all_8_panels.png`); left live on `pekora`.

---

## 2026-12-25 (d) — Theme Panel Letters & Symbolic Icons + Diagnose Plasma 6.8.4 Clipped OSD

**Base commit:** `c00bd72` (`main`)  
**Issues reported:**
1. Volume/brightness flyout OSD was clipped vertically in half (`20 px` tall).
2. Panel letters and symbolic icons (clock, thermal monitor, netspeed, tray, `AndromedaLauncher` button, show desktop) stayed plain off-white (`$FG`) instead of matching the active palette.

### Findings & Root Causes
1. **Clipped OSD (`20 px` tall):**
   - KWin probe confirmed `org.kde.plasmashell` (`osd=true`) had `geom={"x":544,"y":482,"w":278,"h":20}` and `min={"w":20,"h":20}` for both `volumeChanged` and single-line `showText` (deterministic across `miko` and `pekora`).
   - Upstream cause: Plasma `6.8.4-2`'s newly rewritten `Osd.qml` (`/usr/lib64/qt6/qml/org/kde/plasma/workspace/osd/Osd.qml`, compiled into `libplasmashell_osd.so`) binds `height: mainItem.implicitHeight + topPadding + bottomPadding` with no minimum height fallback, unlike `width` (`Math.max(..., Kirigami.Units.gridUnit * 15)`). On initial open after `plasmashell` restart (`21:08:25`), `OsdWindow` got stuck at its `20 px` minimum until a height change forced layout re-evaluation.
   - Triggering a 4-line `showText` (`h=100`) snapped it back; subsequent `volumeChanged`, `brightnessChanged`, single-line `showText`, hiding/reopening, `apply-theme.sh`, and a fresh `plasmashell` restart all stayed at the correct **`h=40 px`**. No hacky fake popup was added to `apply-theme.sh`.
2. **Unthemed panel text & symbolic icons:**
   - Using Plasma's `default` desktop theme made panels pull `[Colors:Window] ForegroundNormal` directly from `kdeglobals`, which is intentionally near-white (`$FG`) for Qt/GTK app legibility.
   - All 8 palettes pass strong WCAG contrast against `BG` (`PRIMARY`: 5.24–10.03:1, `SECONDARY`: 7.58–13.08:1; on `SURFACE`: `PRIMARY` 4.71–8.82:1).

### What Changed
- **[`themes/apply-theme.sh`](themes/apply-theme.sh):**
  - Added `DESKTOP_THEME_ID="hololive-active"` and `DESKTOP_THEME_DIR="$HOME/.local/share/plasma/desktoptheme/$DESKTOP_THEME_ID"`.
  - In `apply_kde_colorscheme()` (still gated by `--no-kde-colors`), generates a lightweight SVG-free Plasma desktop theme overlay (`metadata.json`, `plasmarc`, `colors`) that inherits Breeze SVGs from `default`.
  - Overrides **only** `[Colors:Window]` `ForegroundNormal=$primary` and `ForegroundInactive=$secondary` in the overlay's `colors` file — tinting panel text and all symbolic panel icons (`AndromedaLauncher`, `netspeedWidget`, `thermalmonitor`, system tray, ThinkPad fan icon, digital clock, show desktop, OSD) while keeping Qt/GTK apps and popup views/buttons/tooltips on readable `$FG`.
  - Clears `~/.cache/plasma_theme_hololive-active*.kcache` and applies `hololive-active` via `plasma-apply-desktoptheme` (bouncing via `default` when already active) for instant live updates with zero `plasmashell` restarts.
- **[`themes/README.md`](themes/README.md):** Documented `~/.local/share/plasma/desktoptheme/hololive-active/`.

### Verification
- `bash -n themes/apply-theme.sh` passed.
- Verified live switch `pekora` → `miko` → `pekora` (`--no-wallpaper`) with `plasmashell` PID unchanged (`32086` → `32086`) and zero new journal entries.
- Captured & visually inspected panel crops for both `pekora` (`#818cf8`) and `miko` (`#f472b6`) plus volume OSD (`#818cf8`, full `h=40 px` with speaker icon, bar, and `75%` unclipped).
- Confirmed `OSDPROBE` stayed `{"x":544,"y":472,"w":278,"h":40}` after theme switch.

### Gotcha to Remember
- **Plasma 6.8.4 `Osd.qml` compiled into `libplasmashell_osd.so`:** User-space look-and-feel overrides no longer intercept the OSD. If the OSD ever gets stuck at `h=20 px` again after a `plasmashell` start, either restart `plasma-plasmashell.service` or send a transient multi-line `org.kde.osdService.showText` call to force `OsdWindow` to re-evaluate `height`.
- **Desktop theme color cache:** Switching `hololive-active`'s `colors` file in-place requires deleting `~/.cache/plasma_theme_hololive-active*.kcache` and bouncing `default` → `hololive-active` via `plasma-apply-desktoptheme`.

---

## 2026-12-25 (c) — Full Dark-Mode KDE Theming (Windows, Panel, GTK, Breeze Outline & `AndromedaLauncher` Option B)

**Base commit:** `5a72de6` (`main`)  
**Goal:** Automate dark-mode KDE Plasma 6 theming across windows, panel, popups, GTK 3/4 apps, Breeze window outlines, and `AndromedaLauncher` multi-stop gradients directly from `themes/palettes/*.env`, with zero per-theme KDE files checked into git and automatic discovery of future palettes.

### What Changed
- **[`themes/apply-theme.sh`](themes/apply-theme.sh):**
  - Added `build_theme_list()` to auto-discover any extra `themes/palettes/*.env` files beyond `THEME_ORDER` (sorted alphabetically) and `validate_palette()` to verify required keys and `#RRGGBB` format before generating configs.
  - Added `--no-kde-colors` opt-out flag (KDE color/outline/launcher sync runs **by default** on KDE sessions).
  - Added `apply_kde_colorscheme()` (dark-mode only):
    - Generates `~/.local/share/color-schemes/Hololive-${THEME_ID}.colors` (pruning stale `Hololive-*.colors` for deleted palettes).
    - Uses `$SEL`/`$FG_BRIGHT` for `[Colors:Selection]` (softer dark-mode selection instead of neon `$PRIMARY` blocks), `$SURFACE`/`$BG_DARK`/`$PRIMARY` for `[Colors:Header]` & `[WM]`, and `frameContrast=0.38` in `[KDE]`.
    - Keeps Plasma desktop theme on `default` so panels/popups inherit `kdeglobals` automatically (GTK 3/4 follows via `colorreload-gtk-module`).
    - Clears any stale `kdeglobals [General] AccentColor` **before** calling `plasma-apply-colorscheme` (prevents Plasma 6 from re-tinting `[Colors:Selection]`/`DecorationFocus` with the previous theme's accent). Bounces via `BreezeDark` if re-applying the same scheme ID.
    - Ensures `breezerc [Common] OutlineEnabled=true`, `RoundedCorners=true`, `kdeglobals [KDE] frameContrast=0.38`, and calls `KWin.reconfigure`.
  - Added `apply_launcher_theme()` (**Option B**): pushes `useCustomGlow=true`, `glowColor1`/`glowColor2` (`$PRIMARY`/`$SECONDARY`), `avatarGradient1/2/3` (`$GRAD_A`/`$GRAD_B`/`$GRAD_C`), and `indicatorColor` (`$PRIMARY`) to live `AndromedaLauncher` widgets via `PlasmaShell.evaluateScript` + `reloadConfig()` (never edits `appletsrc` directly while `plasmashell` runs).
- **[`kde/plasmoids/AndromedaLauncher/`](kde/plasmoids/AndromedaLauncher/):**
  - Added `useCustomGlow`, `glowColor1`, `glowColor2`, `avatarGradient1`, `avatarGradient2`, `avatarGradient3` to [`contents/config/main.xml`](kde/plasmoids/AndromedaLauncher/contents/config/main.xml).
  - Updated [`contents/ui/MainView.qml`](kde/plasmoids/AndromedaLauncher/contents/ui/MainView.qml) and [`contents/ui/UserAvatar.qml`](kde/plasmoids/AndromedaLauncher/contents/ui/UserAvatar.qml) to use custom hex entries when `useCustomGlow` is `true`, keeping existing 0/1/2 presets as fallback.
  - Reinstalled live into `~/.local/share/plasma/plasmoids/AndromedaLauncher` and restarted `plasma-plasmashell.service` once to register the new KCfg schema keys.
- **[`kde/setup-kde.sh`](kde/setup-kde.sh):**
  - Guarded `do_save()` to skip snapshotting `kdeglobals` when the live `ColorScheme` starts with `Hololive-` (keeps Breeze Dark baseline clean).
  - Called `themes/apply-theme.sh "$active_theme" --no-wallpaper` at the end of `do_install()` so fresh installs immediately apply matching KDE colors, outlines, and launcher gradients.
- **[`themes/README.md`](themes/README.md):** Documented `--no-kde-colors`, `Hololive-<id>.colors`, Breeze outline tuning, `AndromedaLauncher` live gradient sync, and the 3-step "Add a New Palette" workflow.

### Verification
- `bash -n themes/apply-theme.sh kde/setup-kde.sh` and `main.xml` XML parse passed.
- `themes/apply-theme.sh --dry-run pekora` previewed `.colors`, `breezerc`, `frameContrast=0.38`, and `AndromedaLauncher` gradient payloads.
- Verified palette auto-discovery (`_zztest.env` appeared as #9 in `--list`) and validation (rejected `PRIMARY="nothex"`).
- Tested live switch `pekora` → `fauna` (`--no-wallpaper`) with zero `plasmashell` restarts:
  - `pekora`: `[Colors:Selection] BackgroundNormal=35,48,84`, `DecorationFocus=129,140,248`, `Window BackgroundNormal=12,16,29`.
  - `fauna`: `[Colors:Selection] BackgroundNormal=30,63,59`, `DecorationFocus=45,212,191`, `Window BackgroundNormal=11,20,20`.
  - `breezerc`: `OutlineEnabled=true`, `RoundedCorners=true`; `kdeglobals`: `frameContrast=0.38`.
  - Live `AndromedaLauncher` config updated (`useCustomGlow=true`, palette hexes, `indicatorColor`).
- Journal check: zero new errors from our edits (two pre-existing upstream `AndromedaLauncher` warnings remain: empty dialog / `MenuRepresentation.qml:175` height binding loop).

### Gotcha to Remember
- **Plasma 6 `AccentColor` override:** Never leave/write `kdeglobals [General] AccentColor` alongside a custom `.colors` scheme — Plasma 6 re-tints `[Colors:Selection]` and `DecorationFocus` with the stale `AccentColor` on every subsequent `plasma-apply-colorscheme` call. Clearing `AccentColor` *before* calling `plasma-apply-colorscheme` keeps exact palette RGBs.
- **Breeze outline intensity on Plasma 6.8.4:** `OutlineIntensity` is gone; Breeze reads `kdeglobals [KDE] frameContrast` (0.0–1.0) plus `breezerc [Common] OutlineEnabled=true`.

---

## 2026-12-25 (b) — Fix `fastfetch` & `fish` Live Theme Sync

**Base commit:** `1690471` (`main`)  
**Issue reported:** `fastfetch` and `fish` did not follow the active Hololive VTuber theme properly (tested while on `pekora`: `#818cf8` indigo / `#67e8f9` cyan).

### Root Causes
1. **`fastfetch`:** [`fastfetch/config.jsonc`](fastfetch/config.jsonc) hardcoded ANSI `"cyan"`/`"36"` and `"green"`/`"32"` for logo, title, and all keys, and [`themes/apply-theme.sh`](themes/apply-theme.sh) generated no themed `fastfetch` config. Themes whose primary accent isn't cyan/green (`pekora`, `calli`, `miko`, `ina`, `kronii`) showed mismatched colors.
2. **`fish`:**
   - `theme` in [`fish/config.fish`](fish/config.fish) was an `alias` to `themes/apply-theme.sh` (which runs in a subshell and only reloads Kitty/tmux), so running `theme <id>` inside Fish left Fish's syntax/pager colors, `FZF_DEFAULT_OPTS`, `STARSHIP_CONFIG`, and `LG_CONFIG_FILE` stuck on the previous theme until manually running `reload`.
   - Four Fish 4 theme variables (`fish_color_cwd_root`, `fish_color_host_remote`, `fish_color_status`, `fish_color_history_current`) were unset in `theme.fish` and fell back to `--theme=default`.

### Fixes
- **[`fastfetch/config.jsonc`](fastfetch/config.jsonc):** Changed title `format` from `"{user-name}@{host-name}"` (which printed plain uncolored text) to `"{user-name-colored}{at-symbol-colored}{host-name-colored}"` so `user`/`@`/`host` use the palette colors.
- **[`themes/apply-theme.sh`](themes/apply-theme.sh):**
  - Generates `~/.config/dotfiles-theme/fastfetch.jsonc` from `fastfetch/config.jsonc`, replacing hardcoded ANSI color keys with the active palette's truecolor hex values (`$PRIMARY`, `$SECONDARY`, `$MUTED`).
  - Adds the 4 missing Fish 4 color variables to `theme.fish` so zero variables remain on `--theme=default`.
  - Wraps `fastfetch` in `theme.fish` to pass `-c ~/.config/dotfiles-theme/fastfetch.jsonc` when present.
- **[`fish/config.fish`](fish/config.fish):**
  - Replaced `alias theme=...` with a `function theme` wrapper that automatically re-sources `~/.config/dotfiles-theme/theme.fish` after switching (skipping on `--list`, `--dry-run`, `-h`/`--help`, or non-zero exit).
  - Updated `fish_greeting` to pass `-c ~/.config/dotfiles-theme/fastfetch.jsonc` when present.
- **[`themes/README.md`](themes/README.md):** Documented `~/.config/dotfiles-theme/fastfetch.jsonc`.

### Verification
- `bash -n themes/apply-theme.sh`, `fish -n fish/config.fish`, and `fish -n ~/.config/dotfiles-theme/theme.fish` passed.
- Re-applied `pekora` with `--no-wallpaper`:
  - `fastfetch --pipe false` inside Fish emits truecolor `38;2;129;140;248` (`#818cf8`) and `38;2;103;232;249` (`#67e8f9`).
  - `fish_config theme dump | grep "theme=default"` returns empty (100% synced).

### Gotcha to Remember
- Inside Fish, any command that modifies `theme.fish` must be wrapped in a **function** (not an `alias` / subprocess) if the current shell is supposed to pick up new colors immediately.

---

## 2026-12-25 — Kitty Shortcut, Duplicate Kickoff, InputActions Meld, Installer & Plasmoid Audit

**Base commit:** `0169f0f` (`main`)  
**Machine:** Fedora 45 (`x86_64`), KDE Plasma 6 (Wayland), ThinkPad fan control active

### What Changed

#### 1. Fixed `Ctrl+Alt+T` not opening `kitty`
- **Root cause:** `/usr/share/applications/kitty.desktop` has no `X-KDE-Shortcuts=` line, so KDE Plasma 6's `kglobalacceld` never creates `/component/kitty_desktop`. `kde/setup-kde.sh` cleared Konsole's binding and then tried to set `kitty.desktop:_launch` via D-Bus — which failed silently (and still returned exit `0`, skipping the `kglobalshortcutsrc` merge fallback).
- **Fix:**
  - Added [`kde/applications/kitty.desktop`](kde/applications/kitty.desktop) with `X-KDE-Shortcuts=Ctrl+Alt+T` (mirroring the existing `kde/applications/btop.desktop` pattern).
  - Updated [`kde/setup-kde.sh`](kde/setup-kde.sh): moved `org.kde.konsole.desktop:_launch` into `clear_first`, added a short `sleep 0.5` after `kbuildsycoca6` so `kglobalacceld` registers new `.desktop` files, and exited non-zero from `apply_shortcuts_live()` when any target is missing so `apply_shortcuts_file_merge()` runs as fallback.
  - Updated [`kde/README.md`](kde/README.md) to list `kitty.desktop` under `applications/`.
- **Live fix:** Installed to `~/.local/share/applications/kitty.desktop` and ran `kbuildsycoca6`.
- **Verified:** `org.kde.KGlobalAccel.action 201326676` (`Ctrl+Alt+T`) → `['kitty.desktop', '_launch', 'kitty', 'kitty']`; Konsole `_launch` is unbound (`@ai []`).

#### 2. Removed duplicate right-corner app launcher (`org.kde.plasma.kickoff`)
- **Root cause:** [`kde/config/plasma-org.kde.plasma.desktop-appletsrc`](kde/config/plasma-org.kde.plasma.desktop-appletsrc) already contained only `AndromedaLauncher` (`30`) and no Kickoff (`3`). However, `kde/setup-kde.sh` overwrote `~/.config/plasma-org.kde.plasma.desktop-appletsrc` while `plasmashell` was still running. Immediately afterwards, `plasma-apply-wallpaperimage` caused `plasmashell` to flush its stale in-memory panel (including default Kickoff widget `3`) back over the file, leaving Kickoff at the far right (`AppletOrder=30;4;5;29;28;6;7;23;24;3`).
- **Fix in [`kde/setup-kde.sh`](kde/setup-kde.sh):**
  - Added `preserve_live_activity_id()` so `[Containments][1]` keeps the machine's live `activityId` UUID.
  - Stops `plasma-plasmashell.service` before replacing a changed `plasma-org.kde.plasma.desktop-appletsrc`, starts it afterwards, and waits for `/PlasmaShell` on D-Bus (`wait_for_plasmashell()`).
  - Added `remove_duplicate_kickoff()` to remove any `org.kde.plasma.kickoff` widget from panels that also contain `AndromedaLauncher`.
- **Live fix:** Removed widget `3` (`kickoff`) via `org.kde.PlasmaShell.evaluateScript`, leaving `AndromedaLauncher`, `org.thinkpad.plasma.fan`, and the live `activityId` untouched.
- **Verified:** Live panel is `4:pager, 5:icontasks, 6:marginsseparator, 7:systemtray, 23:digitalclock, 24:showdesktop, 28:thermalmonitor, 29:netspeedWidget, 30:AndromedaLauncher` (`AppletOrder=30;4;5;29;28;6;7;23;24`).

#### 3. Melded InputActions into `--with-kde`
- **[`install.sh`](install.sh):** `--with-kde` now sets both `DO_KDE=true` and `DO_INPUTACTIONS=true`. Added `--no-inputactions` to opt out; kept `--with-inputactions` as a backwards-compatible alias.
- **[`kde/setup-kde.sh`](kde/setup-kde.sh):** Defaulted `DO_INPUTACTIONS=true` (added `--no-inputactions`; kept `--with-inputactions` as alias). If `install_inputactions` fails, it now warns and continues applying the remaining KDE settings instead of aborting.
- **[`README.md`](README.md) & [`kde/README.md`](kde/README.md):** Updated usage flags and InputActions documentation.
- **Verified live:** `/usr/bin/inputactions` and `kwin_gestures.so` are loaded in KWin, `TapToClick=true`, and `inputactions config issues` reports zero issues.

#### 4. Fixes from reviewing the earlier install
- **Active theme wallpaper sync ([`kde/setup-kde.sh`](kde/setup-kde.sh)):**
  - Read `~/.config/dotfiles-theme/current` *before* rendering `kscreenlockerrc` and `plasma-org.kde.plasma.desktop-appletsrc` so templates substitute the active theme directly instead of resetting the desktop to `fauna-desktop.webp`. Warn if `plasma-apply-wallpaperimage` fails.
  - Restored live desktop wallpaper to match the active theme (later switched by user from `calli` to `suisei`).
- **Optional package installs ([`install.sh`](install.sh)):**
  - `sudo dnf install -y lazygit yazi 2>/dev/null || true` previously aborted the entire transaction because `yazi` is missing from Fedora 45 default repos, silently skipping `lazygit` (`lazygit-0.68.0-1.fc45` *is* in `updates`).
  - Changed optional packages in `dnf`, `apt`, and `zypper` to install one package per command.
  - Added an official GitHub release fallback in `install.sh` to install `yazi` and `ya` into `~/.local/bin/` on `x86_64` and `aarch64` (matching `starship`/`zoxide`).
  - Installed **`yazi` `v26.9.1`** and **`ya` `v26.9.1`** live into `~/.local/bin/`.
- **Plasmoid fixes (repo & live):**
  - [`kde/plasmoids/org.kde.netspeedWidget/metadata.json`](kde/plasmoids/org.kde.netspeedWidget/metadata.json): Moved `"KPackageStructure": "Plasma/Applet"` out of `KPlugin` (where it was an array) to a top-level string, eliminating repeated Plasma 6 metadata mismatch warnings.
  - [`kde/plasmoids/org.kde.netspeedWidget/contents/ui/CompactRepresentation.qml`](kde/plasmoids/org.kde.netspeedWidget/contents/ui/CompactRepresentation.qml): Set `active: launchApplicationEnabled` on the `Launcher.qml` `Loader` so missing Plasma 5 module `org.kde.plasma.private.quicklaunch` is not loaded on startup.
  - [`kde/plasmoids/AndromedaLauncher/contents/ui/MainView.qml`](kde/plasmoids/AndromedaLauncher/contents/ui/MainView.qml): Changed `icon.width: icon.height` to `icon.width: 15`, eliminating the QML binding loop warning.
- **Reverted `fish/config.fish`:** Discarded the redundant `set -gx PATH "/home/leo/.local/bin" $PATH` appended by the Antigravity CLI installer (`fish_add_path -g ~/.local/bin ~/bin` is already on line 11).

#### 5. Live cleanup
- Removed 13 superseded `.bak.20261225*` backup files under `~/.config/` (including LibreOffice).
- Verified LibreOffice's `uno_packages` cache only holds the active `lu43226oqk.tmp` / `lu43226oqk.tmp_` directory (`unopkg list` clean).
- Restarted `plasma-plasmashell.service` and verified zero plasmoid warnings in `journalctl --user -u plasma-plasmashell.service`.

### Full Repo Audit (Pre-Commit Check)
- **Bash syntax (`bash -n`):** Passed for all 14 shell scripts (`install.sh`, `gdrive/setup-gdrive.sh`, `kde/setup-kde.sh`, `kde/inputactions/win11-vertical-swipe`, `libreoffice/setup-libreoffice.sh`, `themes/apply-theme.sh`, `thinkpad/fancontrol/**`, `thinkpad/x270/**`). All have `+x` permission.
- **Python syntax (`py_compile`):** Passed for all `.py` files.
- **Unit tests:** `thinkpad/fancontrol/tests` — **9/9 OK** (`0.021s`).
- **JSON / YAML / XML validation:** Passed for all config & metadata files (`kpackagetool6` clean for `org.kde.netspeedWidget`).
- **Secrets scan:** Clean (only mention of `client_secret` is prose in `gdrive/README.md`).
- **`.gitignore`:** Properly ignores `*.bak.*`, `__pycache__/`, `*.pyc`, `thinkpad/fancontrol/plasma/qml_plugin/build/`, `thinkpad/fancontrol/dist/`.

### Gotchas to Remember
- **Never edit `~/.config/plasma-org.kde.plasma.desktop-appletsrc` while `plasmashell` is running** — anything that triggers a save (`plasma-apply-wallpaperimage`, logout, widget tweak) will overwrite the file from in-memory state.
- **Third-party `.desktop` shortcuts on Plasma 6** require `X-KDE-Shortcuts=...` (under `kde/applications/`) or `kglobalacceld` won't expose a `/component/...` D-Bus object.
- **Non-default `kglobalshortcutsrc` entries only:** Once a `.desktop` file sets `X-KDE-Shortcuts=...`, `kglobalacceld` treats it as the default and won't echo it back into `~/.config/kglobalshortcutsrc` — verify live with `gdbus ... org.kde.KGlobalAccel.action <keycode>`.
- **`~/.config/fish/config.fish` is a symlink** into this repo, so external installers that append PATH lines to it will dirty `git status`.
- **Optional packages on `dnf`/`apt`/`zypper`:** Never bundle optional packages in a single install command — one missing package cancels the whole transaction.

### Pending Manual Actions (User)
- ~~**`lazygit`:**~~ Installed and verified (`0.68.0`, `/usr/bin/lazygit`, `rpm -V lazygit` clean).
- **Google Drive (`rclone`):** Deferred by user; connect anytime with `rclone config create gdrive drive scope=drive`.
- **Git identity:** ~~`~/.gitconfig.local` not set on this machine yet~~ — now configured locally for `leonium86`.

---

## Compiled Module Notes (from Folder READMEs)

> No standalone `report*` or `notes*` files exist in any subfolder or git history (only module `README.md` files). All key operational notes, defaults, and gotchas from those READMEs are compiled below.

### `themes/` — Hololive VTuber Theme Switcher ([`themes/README.md`](themes/README.md))
- 8 dark-mode themes (`fauna` default, `suisei`, `gura`, `calli`, `ina`, `miko`, `pekora`, `kronii`).
- Generated theme files live under `~/.config/dotfiles-theme/` (including `fastfetch.jsonc`), `~/.config/btop/themes/hololive-active.theme`, `~/.config/yazi/theme.toml`, `~/.local/share/color-schemes/Hololive-<id>.colors`, and `~/.local/share/plasma/desktoptheme/hololive-active/` so switching themes (`theme <id>`) never dirties `git status`.
- On KDE Plasma 6, applies `hololive-active` (panel text & symbolic icons) and `Hololive-<id>` (clearing stale `AccentColor`, `frameContrast=0.38`, `breezerc` outlines, `KWin.reconfigure`), pushes custom gradients to live `AndromedaLauncher` widgets (skip colors/outlines/launcher sync with `--no-kde-colors`), and updates desktop wallpaper (`plasma-apply-wallpaperimage`), lock screen (`kscreenlockerrc` `Image` & `PreviewImage`), and Plasma Login screen (`/etc/plasmalogin.conf` + `/var/lib/plasmalogin/wallpapers/`, using `sudo` when available). Skip wallpapers with `--no-wallpaper`.
- Adding a new palette: copy a file in `themes/palettes/`, edit dark-mode `#RRGGBB` hex values/metadata (`validate_palette()` checks required keys), and optionally add `<id>-desktop.webp`/`<id>-lock.webp`. New `*.env` files are auto-discovered by `--list` and the interactive picker (`THEME_ORDER` in `themes/apply-theme.sh` is optional for menu position).

### `kde/` — KDE Plasma 6 & InputActions ([`kde/README.md`](kde/README.md))
- **`kwinrc` and `kglobalshortcutsrc` are safe-merged** so monitor `[Tiling]` UUIDs and `switch-to-activity-<uuid>` entries stay intact.
- **Touchpad prefs** (`NaturalScroll`, `TapToClick`, `PointerAcceleration=1.000`) are applied **in-place** inside existing TouchPad sections so device hardware IDs remain portable.
- **`./kde/setup-kde.sh --save`** skips `org.thinkpad.plasma.*` widgets (managed solely by `thinkpad/fancontrol/`), skips `kdeglobals` when the live `ColorScheme` starts with `Hololive-` (keeping the Breeze Dark baseline clean), and only snapshots `.desktop` files already tracked in `kde/applications/`.
- **Install theme sync:** `setup-kde.sh` invokes `themes/apply-theme.sh <active_theme> --no-wallpaper` at the end of install so KDE colors, panel overlay, outlines, and `AndromedaLauncher` gradients match the active theme immediately.
- **InputActions (`kwin_gestures`):** Built from official [InputActions installer](https://github.com/InputActions/installer) (`--ctl --kwin --overlay --latest-stable`) to avoid lagging Copr builds on Plasma 6.8+. Temporary installer files are removed afterwards.
  - Emergency suspend: hold `Backspace + Space + Enter` for 2 seconds.
  - Validate anytime with `inputactions config issues`.
- **Win11 shortcuts:** `Meta+Up`/`Down`/`Shift+Down` (`win11-window-shortcuts` KWin script), `Meta+Tab` Overview, `Meta+M` MinimizeAll, `Meta+Z` Tiles Editor, `Meta+Ctrl+D`/`F4` virtual desktops, `Meta+R` KRunner, `Meta+Shift+S` Spectacle snip (`Meta+Shift+R` region recording), `Ctrl+Alt+T` Kitty, `Ctrl+Shift+Esc` `btop++`.
- **Appearance & behavior:** Breeze Dark, `AnimationDurationFactor=0`, `FocusFollowsMouse` (800 ms), `FocusStealingPreventionLevel=2`, `diminactive` disabled, `8 px` window gaps (`window-gaps` + `[Tiling] padding=8`), opaque always-visible floating bottom panel (thickness 30), Dolphin menubar hidden.

### `gdrive/` — Credential-Free Google Drive Mount ([`gdrive/README.md`](gdrive/README.md))
- Mounts `gdrive:` → `~/GoogleDrive` via `--vfs-cache-mode full` (5G max cache, 24h max age, 15s poll).
- `rclone-gdrive.service` uses `ConditionPathExists=%h/.config/rclone/rclone.conf` so it never crash-loops before OAuth login; `rclone-gdrive.path` watches `rclone.conf` and auto-starts on login.
- **Native Google Docs/Sheets** appear with size `0` (`-1` in `rclone lsf`) — edit those in the browser or save a `.docx`/`.xlsx` copy for LibreOffice.
- **Rate limits:** Shared rclone `client_id` can hit `403 RATE_LIMIT_EXCEEDED`; optionally apply your own Google Cloud Desktop OAuth `client_id`/`client_secret` locally (never commit credentials).

### `libreoffice/` — Microsoft 365 Dark & Office Defaults ([`libreoffice/README.md`](libreoffice/README.md))
- **Close LibreOffice before running `setup-libreoffice.sh`** (it overwrites `registrymodifications.xcu` on exit; the script checks for `soffice.bin`).
- **UI:** `Microsoft365Dark.oxt` (`LibreOfficeTheme=1`, `ApplicationAppearance=2`, `UseOnlyWhiteDocBackground=true`), Tabbed Ribbon (`notebookbar.ui`) across Writer/Calc/Impress/Draw, auto-picked Colibre Dark SVG icons.
- **Defaults:** `.docx`/`.xlsx`/`.pptx` (`WarnAlienFormat=false`), Writer `Calibri` (11 pt body/list, 14 pt headings via `Carlito`/`Caladea`/`Liberation`), Calc `Excel A1` (`Grammar=2`), 5-min local AutoRecovery (`UserAutoSaveEnabled=false`), local `.bak` backups.
- **Google Drive fixes:** `UseDocumentOOoLockFile=false` (keeps `UseDocumentSystemFileLocking=true`) and `TempFileNextToLocalFile=false` so no `.~lock.*#` or `.tmp` files pollute Drive. **Avoid editing the same Drive file on two devices at once.**
- **Revert extension:** `unopkg remove local.libreoffice.Microsoft365Dark`.

### `thinkpad/` & `thinkpad/fancontrol/` — T480 Baseline ([`thinkpad/README.md`](thinkpad/README.md), [`thinkpad/fancontrol/README.md`](thinkpad/fancontrol/README.md))
- **Design:** Preserves normal ThinkPad behavior — default mode is firmware EC **`auto`** (zero writes to `/proc/acpi/ibm/fan` until changed). **No** `PowerProfiles`/`tuned-ppd` coupling, and **no** sleep-mode, CPU governor, RAPL, undervolt, or battery-threshold changes. Stock KDE Power & Battery widget stays untouched.
- **Sensors & safety (`/etc/thinkpad-fancontrol/config.json`):** Dynamic `coretemp`/`pch_*`/`acpitz`/`fan1_input` discovery (`iwlwifi*` display-only, excluded from CPU fan control); `restore_manual_on_boot: false`; `emergency_temp_c: 85.0` (recovers at `<= 77.0°C`); `max_sensor_failures: 3`; `PrepareForSleep` + `ExecStopPost` + `SIGTERM`/`SIGINT` restore EC `auto`.
- **PolicyKit:** `allow_active=yes` for modes and levels `0–7`; `auth_admin_keep` for `disengaged`.
- **Post-install reload (without reboot):** `sudo modprobe -r thinkpad_acpi && sudo modprobe thinkpad_acpi && sudo systemctl restart thinkpad-fancontrol.service`.
- **T480 hardware check:** Verify Thunderbolt 3 NVM firmware `>= 20` (`/sys/bus/thunderbolt/devices/0-0/nvm_version`) and manual authorization (`/sys/bus/thunderbolt/devices/domain0/security`).
- **Uninstall:** `./thinkpad/fancontrol/scripts/uninstall.sh --user` (or `sudo ... --all` / `--all --purge`); also cleans up legacy `org.thinkpad.plasma.t480fan` and `/usr/local/share/doc/thinkpad-t480-fancontrol`.

---

## Earlier Repository History (from `git log`)

| Date | Commit | Summary |
| :--- | :--- | :--- |
| 2026-12-25 | `2e38557` | Fix Kitty shortcut, Kickoff duplication, meld InputActions, add yazi fallback & `report.md` |
| 2026-12-25 | `0169f0f` | Add `--with-inputactions` installer flag and enable `TapToClick` |
| 2026-12-25 | `a0b6de9` | Add Windows 11-style InputActions touchpad gestures to KDE setup |
| 2026-12-24 | `8c8a5d9` | Sync Plasma Login screen wallpaper with lock screen on theme switch |
| 2026-12-24 | `6b57909` | Add compressed Hololive theme wallpapers & wire KDE switching |
| 2026-12-24 | `26fac95` | Add Hololive VTuber theme switcher, `tmux`/`yazi`/`gh` & cleanup |
| 2026-12-24 | `ef3aae1` | Safe-merge KDE setup, sync live tweaks & finish Win11 shortcuts (`btop`) |
| 2026-12-24 | `7b940ec` | Add Windows 11-style KDE window shortcuts & KWin script |
| 2026-12-23 | `224d6c2` | Polish documentation, add module READMEs & fix script `--help` flags |
| 2026-12-23 | `e86d384` | Add LibreOffice Microsoft 365 Dark theme, defaults & Google Drive fixes |
| 2026-12-23 | `383c3a4` | Standardize tree around T480 baseline, remove X220 (`x220/fancontrol/README.md`), share fancontrol with X270 |
| 2026-12-23 | `810c72f` | Add ThinkPad T480 fan control (`--with-t480`) and sync T480 tweaks |
| 2026-12-08 | `0e46428` | Add ThinkPad X220 fan control (`--with-x220`, later removed in `383c3a4`) |
| 2026-12-04 | `de13a62` | Add KDE Plasma 6 setup, portable git/nano configs, and `--with-kde` flag |
| 2026-11-28 | `fa90985` | Update `README.md` |
| 2026-11-28 | `69366dc` | Reorganize `README.md` with full repo layout, flags, `gdrive`, and `x270` docs |
| 2026-11-28 | `5b5cc44` | Add credential-free rclone Google Drive setup for Nautilus and Dolphin |
| 2026-11-28 | `ce91e54` | Rename thinkpad extras to model-specific `x270` |
| 2026-11-28 | `395bcbf` | Add `bat`, `btop` (pine-teal theme), and optional ThinkPad extras |
| 2026-11-28 | `eeeee38` | Initial dotfiles setup (Deep Pine & Luminous Teal) |
