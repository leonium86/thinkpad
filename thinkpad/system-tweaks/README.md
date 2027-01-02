# Fedora / ThinkPad Host Tweaks (`thinkpad/system-tweaks/`)

Opt-in reproducible script capturing the host-level tweaks applied to this Fedora ThinkPad T480 (not run automatically by [`install.sh`](../../install.sh)).

## Flags

```bash
./thinkpad/system-tweaks/setup-system-tweaks.sh --all --dry-run   # preview
sudo ./thinkpad/system-tweaks/setup-system-tweaks.sh --all         # apply all
```

Or pick individual tweaks:
- `--multimedia` — enable RPM Fusion Free/Nonfree, swap `ffmpeg-free` → `ffmpeg`, update `@multimedia`, install nonfree `intel-media-driver` (H.264/HEVC/VC-1 HW decode & encode on Intel UHD 620).
- `--dot` — strict DNS-over-TLS (`Quad9` primary + `Cloudflare` failover, `DNSOverTLS=yes`, `Domains=~.`) in `/etc/systemd/resolved.conf.d/dot.conf`.
- `--boot` — disable `NetworkManager-wait-online.service` (~5s faster boot on Wi-Fi laptops).
- `--zram` — ZRAM-first sysctls (`swappiness=180`, `page-cluster=0`, `watermark_boost_factor=0`, `watermark_scale_factor=125`) in `/etc/sysctl.d/99-zram-tuning.conf`.
- `--journald` — cap `systemd-journald` disk usage at `200M` (`50M` per file) in `/etc/systemd/journald.conf.d/size.conf`.
- `--mac-rand` — enable Wi-Fi scan & per-SSID stable MAC randomization (`wifi.scan-rand-mac-address=yes`, `wifi.cloned-mac-address=stable-ssid`) in `/etc/NetworkManager/conf.d/10-mac-randomization.conf`.
