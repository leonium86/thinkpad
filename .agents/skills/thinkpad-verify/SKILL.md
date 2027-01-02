---
name: thinkpad-verify
description: >-
  Run compact syntax, unit test, Hololive palette invariant, KDE dry-run, and
  live service/deploy checks for the ~/thinkpad dotfiles repo. Use after editing
  files in ~/thinkpad or when asked to audit/verify the dotfiles repo.
---

# ThinkPad Dotfiles Verification

Run the single-shot verifier instead of issuing separate ad-hoc check commands:

```bash
bash ~/thinkpad/.agents/skills/thinkpad-verify/scripts/check.sh       # full local + live checks
bash ~/thinkpad/.agents/skills/thinkpad-verify/scripts/check.sh --ci  # CI mode (skips live checks)
```

What it checks:
- `bash -n` on tracked `*.sh`, `py_compile` on tracked `*.py`, `fish -n` on tracked `*.fish`
- `thinkpad/fancontrol` unit tests (`unittest discover`)
- All `themes/palettes/*.env`: required keys, `#RRGGBB` format, `DIM/BG >= 2.0`, `FG/BG >= 12.0`, primary hue separation `>= 25°`
- `themes/palette-gallery.svg` matches `themes/palettes/*.env` (`generate-palette-gallery.py --check`)
- Secret-pattern scan across tracked files (tokens, private keys, API keys)
- *(local mode only)* `kde/setup-kde.sh --dry-run` key summary, live `hololive-tray-tint.service` and `rclone-gdrive.service` state, `btop` dual-battery patch stamp match, sleep/hibernate state (`HandleLidSwitch`, `CanHibernate`), power-profile-on-battery check, `thinkpad-fanctl status`, and whether `/usr/local/lib/thinkpad-fancontrol/thinkpad_fancontrol/{daemon.py,sensors.py}` matches repo

## Notes

- Keep `report.md` reads targeted (only the top ~40 lines when checking recent history) unless older context is needed.
- Always follow [AGENTS.md](../../../AGENTS.md) after repo edits: prepend a dated entry to `report.md`, stage only task files, commit, and `git push origin main`.
- If `fancontrol` files report `PENDING DEPLOY`, remind the user to run `sudo ~/thinkpad/thinkpad/fancontrol/setup-fancontrol.sh` (no passwordless `sudo`).
