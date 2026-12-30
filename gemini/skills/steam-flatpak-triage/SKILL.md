---
name: steam-flatpak-triage
description: >-
  Diagnose and fix non-Steam games added to Flatpak Steam (broken portal paths,
  missing ~/Games permissions, missing H.264/AAC video codecs/sprites, or hung
  Steam launches). Use when the user asks about Steam shortcuts, Proton, or
  non-Steam games under ~/Games.
---

# Flatpak Steam Non-Steam Game Triage

Skip directory hunting by checking these exact paths first.

## Key Paths
- **Flatpak app ID:** `com.valvesoftware.Steam`
- **Steam root:** `~/.var/app/com.valvesoftware.Steam/.local/share/Steam`
- **Non-Steam shortcuts:** `~/.var/app/com.valvesoftware.Steam/.local/share/Steam/userdata/1068720460/config/shortcuts.vdf`
- **Compat mapping:** `~/.var/app/com.valvesoftware.Steam/.local/share/Steam/config/config.vdf`
- **Compat log:** `~/.var/app/com.valvesoftware.Steam/.local/share/Steam/logs/compat_log.txt`
- **Games folder:** `/home/leo/Games`

## Common Checks & Fixes

1. **Games won't launch / missing DLLs or data folders**
   - Check sandbox perms: `flatpak info --show-permissions com.valvesoftware.Steam | grep filesystems`
   - Ensure `/home/leo/Games` is granted (`flatpak override --user --filesystem=/home/leo/Games com.valvesoftware.Steam`).
   - Check `shortcuts.vdf` for `/run/flatpak/doc/...` portal paths (those isolate a single `.exe`). Always back up `shortcuts.vdf` (`*.bak-YYYYMMDD-HHMMSS`) before rewriting paths to `/home/leo/Games/...`.

2. **Missing cutscenes, intro music, or animated video sprites**
   - `Proton - Experimental` omits H.264/AAC decoders.
   - Use **`GE-Proton (Flatpak)`** (e.g. `GE-Proton11-20`) mapped via `CompatToolMapping` in `config.vdf` (back up `config.vdf` first) and confirm pickup in `compat_log.txt`.
   - If non-video sprites are still corrupted on Intel UHD 620 (Gen9.5 / ANV), check DXVK descriptor heap/buffer flags.

3. **Game refuses to start / Steam stuck**
   - Check running Steam processes (`ps aux | grep -i steam | grep -v grep`) and `compat_log.txt` / `content_log.txt` for hung `ShowInterstitials` prompts before restarting Steam.

## Validation
- Re-parse modified `shortcuts.vdf` / `config.vdf` before launching Steam.
- Verify the active Proton tool and launch timestamp in `compat_log.txt`.
