# Dotfiles Engineering Diary (`report.md`)

> **Rule for future sessions:** Every change made to this repo gets a new dated entry at the **top** of this file with: what changed, why, root cause (if a bug), how it was verified, and any gotchas to remember. Think of this as the repo's memory so nothing gets forgotten or re-broken.

---

## 2027-01-02 (g) — Add `--mac-rand`, Track `spectaclerc`/`klipperrc`, Check Firmware & Remove `iwd`

**Base commit:** `6f38a2c` (`main`)  
**What changed:**
- **NetworkManager MAC randomization ([`thinkpad/system-tweaks/setup-system-tweaks.sh`](thinkpad/system-tweaks/setup-system-tweaks.sh)):** Added `--mac-rand` (included in `--all`) writing `/etc/NetworkManager/conf.d/10-mac-randomization.conf` (`wifi.scan-rand-mac-address=yes`, `wifi.cloned-mac-address=stable-ssid`) and reloading NM config. Live on `wlp3s0` (`7a:b9:48:b0:f9:76` vs `permaddr 48:a4:72:97:c6:60`). Cleared hardcoded `connection.interface-name: wlp3s0` on both saved Wi-Fi profiles.
- **KDE defaults ([`kde/config/spectaclerc`](kde/config/spectaclerc), [`kde/config/klipperrc`](kde/config/klipperrc), [`kde/setup-kde.sh`](kde/setup-kde.sh)):** Added persistent clipboard history (`KeepClipboardContents=true`, `MaxClipItems=50`, `IgnoreImages=false`) and Spectacle auto-save/copy defaults to `CONFIG_MAP` and `~/.config/`.
- **Live host checks & cleanup (outside repo):** Installed `powertop 2.15`; ran `fwupdmgr get-updates` (EC, Intel ME, BIOS, and Thunderbolt are up to date; `UEFI dbx` `20260402` → `20260707` pending, High urgency, requires reboot); removed `iwd`/`libell` and `/etc/iwd/` per preference, leaving `wpa_supplicant` active.
- Updated [`thinkpad/system-tweaks/README.md`](thinkpad/system-tweaks/README.md), [`thinkpad/README.md`](thinkpad/README.md), and [`README.md`](README.md).

### Gotchas (`iwd` trial deferred)
- Hardcoded `connection.interface-name: wlp3s0` on saved NetworkManager profiles blocked `iwd`'s `wlan0` from matching them, and stopping `iwd` tore down the `phy0` netdev (requiring `iw phy phy0 interface add wlp3s0 type managed`).
- Retrying with `[DriverQuirks] DefaultInterface=iwlwifi`, `AddressRandomization=network`, and cleared `interface-name` preserved `wlp3s0`, but `iwd` logged `Could not register frame watch type 00d0: -114` and did not reconnect within 20 s (AP on channel 13). Rolled back to `wpa_supplicant` and uninstalled `iwd` to revisit later.

### Verification
- `bash -n`, `setup-system-tweaks.sh --all --dry-run`, and full `thinkpad-verify` (`check.sh`) all passed.
- Verified `package iwd is not installed`, `/etc/iwd` absent, `wpa_supplicant` & `NetworkManager` active, and `wlp3s0` connected to `CHARIAS_L2.4G@SKYLINK_NETWORK` with randomized MAC.

---

## 2027-01-02 (f) — Add `sysup` Helper, Firefox `user.js`, `system-tweaks/`, `journald` Cap & Quiet `drkonqi` Pickup

**Base commit:** `ed1dd08` (`main`)  
**What changed:**
- **Fish `sysup` helper ([`fish/config.fish`](fish/config.fish)):** One-command updater running `dnf`/`pacman`/`apt`/`zypper` upgrade, `flatpak update`, `btop/build-btop.sh` stamp check, `thinkpad-verify`, and `dnf needs-restarting -r`.
- **Firefox defaults ([`firefox/user.js`](firefox/user.js), [`firefox/README.md`](firefox/README.md)):** Site-safe config locking in VA-API HW decode (`gfx.webrender.all`, `media.ffmpeg.vaapi.enabled`, `media.rdd-ffmpeg.enabled`, `media.hardware-video-decoding.force-enabled`), KDE XDG file picker portal, and disabling telemetry/studies/Pocket/sponsored content. Installed to `~/.config/mozilla/firefox/x9z9rslq.default-release/user.js` (Fedora XDG path; profile ID not tracked in git).
- **Host tweaks module ([`thinkpad/system-tweaks/`](thinkpad/system-tweaks/README.md)):** Opt-in [`setup-system-tweaks.sh`](thinkpad/system-tweaks/setup-system-tweaks.sh) capturing `--multimedia` (RPM Fusion + `ffmpeg` + `intel-media-driver`), `--dot` (strict Quad9/Cloudflare DoT), `--boot` (disable `NetworkManager-wait-online.service`), `--zram` (`swappiness=180`, `page-cluster=0`, `watermark_boost_factor=0`, `watermark_scale_factor=125`), and `--journald` (`SystemMaxUse=200M`, `SystemMaxFileSize=50M`), plus `--all` and `--dry-run`.
- **Live host cleanup:** Applied `--journald` (`/etc/systemd/journald.conf.d/size.conf`), and masked/reset `drkonqi-coredump-pickup.service` (known `RuntimeMaxSec=30 minutes` timeout noise; `drkonqi-coredump-launcher.socket` stays `active`).
- Updated [`thinkpad/README.md`](thinkpad/README.md), [`README.md`](README.md), and [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (`setup-system-tweaks.sh --help`).

### Verification
- `bash -n`, `fish -n`, `setup-system-tweaks.sh --all --dry-run`, and `fish -i -c 'type -q sysup'` passed.
- Both `systemctl --failed` and `systemctl --user --failed` are now **empty** (`[]`).
- `thinkpad-verify` (`check.sh`) passed cleanly.

---

## 2027-01-02 (e) — Add `power-profile-guard` & Battery Profile Check in `thinkpad-verify`

**Base commit:** `b88d7eb` (`main`)  
**What changed:**
- Added [`thinkpad/power-profile-guard/`](thinkpad/power-profile-guard/) (opt-in; **not** auto-run by `install.sh`):
  - [`power-profile-guard.sh`](thinkpad/power-profile-guard/power-profile-guard.sh): checks if all `Mains` supplies report `online=0`; if `ActiveProfile` is `performance` (or `tuned-adm active` is `throughput-performance`), switches back to `balanced` (`balanced-battery` on battery) via `busctl` (falling back to `tuned-adm`) and logs via `logger`.
  - [`99-power-profile-guard.rules`](thinkpad/power-profile-guard/99-power-profile-guard.rules) + [`power-profile-guard.service`](thinkpad/power-profile-guard/power-profile-guard.service): triggers on AC unplug (`udev` → `systemctl --no-block start`) and once at boot (`multi-user.target`, after `tuned-ppd.service`).
  - [`setup-power-profile-guard.sh`](thinkpad/power-profile-guard/setup-power-profile-guard.sh) (`--dry-run`, `--uninstall`) and [`README.md`](thinkpad/power-profile-guard/README.md).
- Added a live `power-profile` check to [`.agents/skills/thinkpad-verify/scripts/check.sh`](.agents/skills/thinkpad-verify/scripts/check.sh) (warns if `performance` is active while `AC=0`), updated [`SKILL.md`](.agents/skills/thinkpad-verify/SKILL.md), [`thinkpad/README.md`](thinkpad/README.md), [`README.md`](README.md), and [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (`--help` check).
- Archived `2026-12-28 (d)/(c)/(b)` entries verbatim to [`report-archive.md`](report-archive.md) to keep `report.md` compact.

### Why & Host Context
- Earlier today, `tuned` stayed manually pinned to `throughput-performance` on battery (`~3.4 GHz` idle, `51–55°C` spiking to `65°C`). Switching to `balanced-battery` dropped idle clocks to `750–800 MHz` and temps to `45–46°C`.
- Also completed today on the host (outside repo): enabled RPM Fusion Free/Nonfree + full `ffmpeg` + nonfree `intel-media-driver` (unlocking H.264/HEVC/VC-1 HW decode & encode in `vainfo`), and strict DNS-over-TLS (`Quad9` primary + `Cloudflare` failover, `DNSOverTLS=yes`) in `/etc/systemd/resolved.conf.d/dot.conf`.

### Verification
- `bash -n` passed on all new/edited scripts; `setup-power-profile-guard.sh --dry-run` verified.
- Installed live via `pkexec`: `power-profile-guard.service` `enabled`, SELinux labels `bin_t`/`power_unit_file_t`/`udev_rules_t`.
- `check.sh` passed (`power-profile: balanced (AC=0)`, all checks green).

---

## 2027-01-02 (d) — Harden GitHub Repo, Actions Supply Chain & Secret Guards

**Base commit:** `e59999f` (`main`)  
**What changed:**
- **Workflow hardening:** Pinned `actions/checkout` to immutable SHA `3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` with `persist-credentials: false`, set top-level `permissions: {}` with minimal job permissions in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) and [`.github/workflows/btop-patch-check.yml`](.github/workflows/btop-patch-check.yml), moved `${{ ... }}` step outputs into `env:` vars, and validated upstream `btop` tag format before `git clone`.
- **Repo security files:** Added [`.github/CODEOWNERS`](.github/CODEOWNERS) (`* @leonium86`), [`.github/dependabot.yml`](.github/dependabot.yml) (weekly `github-actions` updates), [`SECURITY.md`](SECURITY.md) (private reporting & hygiene policy), expanded [`.gitignore`](.gitignore) for credential/key/override files (preserving `!themes/palettes/*.env`), and added secret-pattern scanning to [`.agents/skills/thinkpad-verify/scripts/check.sh`](.agents/skills/thinkpad-verify/scripts/check.sh) (+ [`SKILL.md`](.agents/skills/thinkpad-verify/SKILL.md)).
- **Live GitHub settings (`leonium86/thinkpad`):** Enabled Dependabot vulnerability alerts, automated security fixes, and private vulnerability reporting; restricted Actions to GitHub-owned actions with `sha_pinning_required=true`; created active ruleset `protect-main` (`id=31069532`) blocking branch deletion and force-pushes (`non_fast_forward`) while preserving normal fast-forward pushes.

### Verification
- `yaml.safe_load` passed on `ci.yml`, `btop-patch-check.yml`, and `dependabot.yml`; `git check-ignore` confirmed `rclone.conf`/`.env`/`id_ed25519` are ignored while `themes/palettes/fauna.env` is not.
- `check.sh --ci` and full `check.sh` passed including the new secret-pattern scan.
- Note: `secret_scanning_non_provider_patterns` and `secret_scanning_validity_checks` remain `disabled` (unsupported on this plan); `secret_scanning` and `secret_scanning_push_protection` remain `enabled`. Commit signing (`commit.gpgsign`) was left unchanged.

---

## 2027-01-02 (c) — Bump `btop` to `v1.4.8` & `actions/checkout` to `@v7`

**Base commit:** `d9eb896` (`main`)  
**What changed:**
- Updated `BTOP_VERSION` (and header comment) in [`btop/build-btop.sh`](btop/build-btop.sh) from `v1.4.7` to **`v1.4.8`** (upstream release includes thread deadlock/power-event stall fixes, deferred `SIGWINCH` handling, and theme-name loading).
- Bumped `actions/checkout` from `@v4` (Node 20 deprecation notice) to **`@v7`** (`node24`) in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) and [`.github/workflows/btop-patch-check.yml`](.github/workflows/btop-patch-check.yml).

### Verification
- `git apply --check btop/patches/dual-battery.patch` passed cleanly on `aristocratos/btop` `v1.4.8`.
- Built and installed `btop 1.4.8+cf1da59` to `~/.local/bin/btop` cleanly (`49s`, zero errors/warnings); second invocation skipped via build stamp (`already up to date`).
- Verified `actions/checkout@v7` uses `node24` (`refs/tags/v7` exists).
- Verified `check.sh` reports `btop patch (v1.4.8): MATCH` and all other checks pass.

---

## 2027-01-02 (b) — Add GitHub Actions CI, Weekly `btop` Patch Check & Palette Gallery SVG

**Base commit:** `00c0f7f` (`main`)  
**What changed:**
- Added [`--ci`](.agents/skills/thinkpad-verify/scripts/check.sh) mode to `thinkpad-verify` (skips live KDE/systemd/D-Bus checks while running syntax, `fancontrol` unit tests, palette invariants, and palette gallery drift check).
- Added [`.github/workflows/ci.yml`](.github/workflows/ci.yml): runs on `push` to `main`, `pull_request`, and `workflow_dispatch`; installs `fish`, `python3-dbus`, and `python3-gi`, runs `check.sh --ci`, and verifies `--help`/`--list` flags across `install.sh`, `btop/build-btop.sh`, `thinkpad/hibernate/setup-hibernate.sh`, and `themes/apply-theme.sh`.
- Added [`.github/workflows/btop-patch-check.yml`](.github/workflows/btop-patch-check.yml): runs weekly (`0 6 * * 1` UTC) and manually; checks `btop/patches/dual-battery.patch` against both pinned `BTOP_VERSION` and latest `aristocratos/btop` release, writes a summary table, and opens a single deduplicated tracking issue only on scheduled runs when a newer upstream release exists.
- Added [`themes/generate-palette-gallery.py`](themes/generate-palette-gallery.py) (stdlib-only, supports `--check`) and generated [`themes/palette-gallery.svg`](themes/palette-gallery.svg) (8 dark-mode swatch cards with gradients, hex values, and `FG/BG` + `DIM/BG` contrast ratios).
- Embedded the gallery and CI badge in [`README.md`](README.md) and [`themes/README.md`](themes/README.md); updated [`.agents/skills/thinkpad-verify/SKILL.md`](.agents/skills/thinkpad-verify/SKILL.md).

### Verification
- `py_compile` passed on `themes/generate-palette-gallery.py`; `palette-gallery.svg` validated as well-formed XML (`908×764`).
- Both workflow files parsed cleanly via `yaml.safe_load`.
- `check.sh --ci`, CLI `--help`/`--list` checks, and full live `check.sh` all passed.

---

## 2027-01-02 — Track Opt-In Hibernate Setup, `plasmalogin` Polkit Fix & Extend `thinkpad-verify`

**Base commit:** `ae03075` (`main`)  
**What changed:**
- Added [`thinkpad/hibernate/`](thinkpad/hibernate/) (opt-in; **not** auto-run by `install.sh`):
  - [`setup-hibernate.sh`](thinkpad/hibernate/setup-hibernate.sh): reproducible Fedora Btrfs swapfile hibernation script (`/swap/swapfile`, `16g`, SELinux `swapfile_t`, `pri=0` preserving `/dev/zram0` at `pri=100`, dracut `resume` module, `grubby` `resume=`/`resume_offset=`, and `plasmalogin` polkit rule) supporting `--keep-s3` (default), `--suspend-then-hibernate [DUR]` (default `1h`), `--replace-s3`, `--revert-sleep`, `--size`, and non-root `--dry-run`.
  - [`10-plasmalogin-no-hibernate.rules`](thinkpad/hibernate/10-plasmalogin-no-hibernate.rules): denies `org.freedesktop.login1.hibernate*` for user `plasmalogin` only so `plasma-login-greeter` hides/blocks Hibernate while logged-in desktop Hibernate and `systemctl hibernate` stay available.
  - [`README.md`](thinkpad/hibernate/README.md): usage, PowerDevil note, and verification commands.
- Updated [`thinkpad/README.md`](thinkpad/README.md) and [`README.md`](README.md) to document `thinkpad/hibernate/`.
- Extended [`.agents/skills/thinkpad-verify/scripts/check.sh`](.agents/skills/thinkpad-verify/scripts/check.sh) and [`SKILL.md`](.agents/skills/thinkpad-verify/SKILL.md) to check `rclone-gdrive.service`, `btop` dual-battery patch stamp match (`version` + `patch_sha256` + `bin_sha256`), and live sleep/hibernate status (`HandleLidSwitch`, `CanHibernate`).

### Why & Context
- Earlier today, hibernation was configured on this laptop with lid/suspend mapped to hibernate, which surfaced a Plasma 6.8.4 `plasma-login-greeter` quirk triggering 3 unintended hibernations on first boot (fixed via `10-plasmalogin-no-hibernate.rules`).
- Lid/suspend actions were then reverted to original S3 (`deep`) sleep (`~/.config/powerdevilrc` and `/etc/systemd/logind.conf.d/hibernate.conf` removed) while keeping `/swap/swapfile` and `CanHibernate=yes` intact.
- Tracking the setup and polkit rule in `thinkpad/hibernate/` makes future reinstalls reproducible without altering default S3 sleep.
- `rclone-gdrive.service` (`~/.config/rclone/rclone.conf`) is now configured and `active`, and the earlier pending `fancontrol` system deploy (`daemon.py`, `sensors.py`) is now in sync (`MATCH`).

### Verification
- `bash -n` passed on `thinkpad/hibernate/setup-hibernate.sh` and `.agents/skills/thinkpad-verify/scripts/check.sh`.
- Verified `setup-hibernate.sh --dry-run` across default (`--keep-s3`), `--suspend-then-hibernate 2h`, `--replace-s3`, and `--revert-sleep` as non-root.
- Ran `bash .agents/skills/thinkpad-verify/scripts/check.sh` — all checks passed (`hololive-tray-tint: active`, `rclone-gdrive: active`, `btop patch (v1.4.7): MATCH`, `sleep/hibernate: lid=suspend, CanHibernate=yes`, `fancontrol daemon.py/sensors.py: MATCH`).

---

## 2026-12-31 (d) — Tint `IconName`+`IconThemePath` Tray Icons (Fixes White Steam Icon)

**Base commit:** `5cc4de6` (`main`)  
**Issue:** Steam's tray icon stayed white/grey next to the themed Discord icon on `pekora`.

### Root Cause
- Unlike Discord (which exports raw `IconPixmap` bytes), Steam registers `/org/ayatana/NotificationItem/steam` with `IconName='steam_tray_mono'` and `IconThemePath='/home/leo/.var/app/com.valvesoftware.Steam/.local/share/Steam/public'` and **no `IconPixmap` property**.
- `hololive-tray-tint.py` only inspected `IconPixmap`, so `_should_mirror()` skipped Steam (and any similar Ayatana app).

### Fix
- Added `load_icon_file_argb32()` (Pillow with `GdkPixbuf` fallback for SVG/raster), `resolve_icon_name_pixmaps()`, and `get_item_pixmaps()` in [`kde/tray-tint/hololive-tray-tint.py`](kde/tray-tint/hololive-tray-tint.py).
- Updated `_should_mirror()`, `refresh_all_props()`, `_on_new_icon()`, `_on_new_attention_icon()`, and `_on_new_overlay_icon()` to fall back to `IconName`/`AttentionIconName`/`OverlayIconName` + `IconThemePath` when `IconPixmap` is absent.

### Verification
- Verified `steam_tray_mono.png` (`48×48 RGBA`, `100.0%` neutral bright opaque pixels) and Steam dbusmenu (`rev=242, children=16`).
- Deployed to `~/.local/bin/hololive-tray-tint`, restarted `hololive-tray-tint.service`, and confirmed both `discord_status_icon_1` and `steam` are mirrored to `#ff7a1a` with zero errors.
- Ran `bash .agents/skills/thinkpad-verify/scripts/check.sh` — all checks passed.

---

## 2026-12-31 (c) — Archive `report.md`, Add Machine Facts & Track Global Gemini Config

**Base commit:** `d22167c` (`main`)  
**What changed:**
- Archived older diary entries (`2026-12-28` through `2026-12-25` + `Earlier Repository History`) verbatim into [`report-archive.md`](report-archive.md), keeping the latest 5 entries and *Compiled Module Notes* in `report.md` (708 → 199 lines).
- Added concise machine/environment facts (T480, `BAT0`/`BAT1`, Intel UHD 620, Fedora / Plasma 6.8.4, no passwordless `sudo`, `hololive-tray-tint` copy/restart rule) and `report-archive.md` policy to [`AGENTS.md`](AGENTS.md).
- Moved global `~/.gemini/config/{AGENTS.md,skills/resume-task,skills/steam-flatpak-triage}` into [`gemini/`](gemini/) and added symlinks in [`install.sh`](install.sh) (`link_configs()`).

### Why
- Reduces baseline context cost when checking `report.md` and avoids re-probing machine facts across sessions.
- Keeps custom Antigravity skills and global pointer rules versioned and reproducible on reinstall.

### Verification
- Verified live symlinks in `~/.gemini/config/` point to `~/thinkpad/gemini/...`.
- Ran `bash .agents/skills/thinkpad-verify/scripts/check.sh` and `python3 ~/.gemini/config/skills/resume-task/scripts/resume.py --count 2`.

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

---

> Older entries (`2026-12-28` and earlier) and earlier git history are archived verbatim in [`report-archive.md`](report-archive.md).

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
