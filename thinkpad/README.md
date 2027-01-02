# ThinkPad Tooling (`thinkpad/`)

ThinkPad setup built around the **ThinkPad T480** standard baseline — preserving normal ThinkPad behavior (no `tuned-ppd`/power-profile coupling, and no sleep-mode, CPU governor, RAPL, undervolt, or battery-threshold changes).

## Install

Included by default when running `./install.sh` (skip with `--no-fancontrol`), or standalone:

```bash
./thinkpad/fancontrol/setup-fancontrol.sh
```

See the module guide for standalone flags and details:
- **[`fancontrol/`](fancontrol/README.md)** — safe systemd/D-Bus daemon (`thinkpad-fand`), CLI (`thinkpad-fanctl`), PolicyKit rules, unit tests, and Plasma 6 tray widget (`org.thinkpad.plasma.fan`). Defaults to firmware EC `auto` (zero writes until switched).
- **[`hibernate/`](hibernate/README.md)** — opt-in Btrfs swapfile hibernation setup (`--keep-s3` default, `--suspend-then-hibernate`, `--replace-s3`, `--revert-sleep`) plus the `plasmalogin` polkit rule preventing accidental login-screen hibernation. *(Not run automatically by `install.sh`.)*
- **[`power-profile-guard/`](power-profile-guard/README.md)** — opt-in `udev` + oneshot guard that switches `performance` (`throughput-performance`) back to `balanced` on AC unplug or battery boot.
- **[`system-tweaks/`](system-tweaks/README.md)** — opt-in reproducible script for RPM Fusion HW video decode, strict DNS-over-TLS, faster boot (`wait-online`), ZRAM sysctls, `journald` cap, and Wi-Fi MAC randomization.

## Quick Commands

```bash
thinkpad-fanctl status
thinkpad-fanctl status --json
thinkpad-fanctl set-mode quiet       # or balanced, performance, auto
thinkpad-fanctl set-level 3          # 0-7, auto, or disengaged (admin auth)
thinkpad-fanctl auto                 # restore standard EC auto
```

## Uninstall Fan Control

```bash
./thinkpad/fancontrol/scripts/uninstall.sh --user          # remove Plasma tray widget
sudo ./thinkpad/fancontrol/scripts/uninstall.sh --all      # remove widget + daemon & restore EC auto
sudo ./thinkpad/fancontrol/scripts/uninstall.sh --all --purge  # also remove /etc & /var/lib state
```

*(Also cleans up the legacy `org.thinkpad.plasma.t480fan` plasmoid and `/usr/local/share/doc/thinkpad-t480-fancontrol` directory if present.)*

## T480 Hardware Check Notes

Verify Thunderbolt 3 NVM firmware is `>= 20` (avoids the older flash wear-out bug) and manual authorization is active:

```bash
cat /sys/bus/thunderbolt/devices/0-0/nvm_version
cat /sys/bus/thunderbolt/devices/domain0/security
```
