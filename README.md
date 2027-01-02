# Leonium's ThinkPad Dotfiles

[![CI](https://github.com/leonium86/thinkpad/actions/workflows/ci.yml/badge.svg)](https://github.com/leonium86/thinkpad/actions/workflows/ci.yml)

Cross-distro Linux setup built around the **ThinkPad T480** baseline, featuring selectable **Hololive VTuber** terminal/dev color themes (**Kitty + Fish + Starship + Fastfetch + bat + btop + tmux + Yazi + git-delta + Lazygit + Nano + Git + GitHub CLI + JetBrainsMono Nerd Font**), credential-free **Google Drive (`rclone`)** integration, **LibreOffice** styled after **Microsoft 365 Dark** with Office defaults, **KDE Plasma 6** preferences (with Windows 11 shortcuts & InputActions touchpad gestures), and safe **ThinkPad fan control** (`thinkpad-fand` / `thinkpad-fanctl` / Plasma tray widget).

Supports **Fedora (`dnf`)**, **Arch (`pacman`)**, **Ubuntu/Debian (`apt`)**, and **openSUSE (`zypper`)**.

---

## Quick Start

```bash
git clone https://github.com/leonium86/thinkpad.git ~/thinkpad && ~/thinkpad/install.sh
```

Or via `curl` (before `git` is installed):

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/leonium86/thinkpad/main/install.sh)"
```

---

## Installer Flags

Everything runs by default (including KDE Plasma 6, InputActions, and ThinkPad fan control). Use flags to opt out or customize:

| Flag | Description |
| :--- | :--- |
| `--no-kde` | Skip [`kde/setup-kde.sh`](kde/README.md) (KDE Plasma 6 theme, KWin, shortcuts, plasmoids, wallpapers & [InputActions](kde/README.md#windows-11-touchpad-gestures-inputactions)) |
| `--no-inputactions` | Skip building & installing the InputActions KWin plugin |
| `--no-fancontrol` | Skip [`thinkpad/fancontrol/setup-fancontrol.sh`](thinkpad/fancontrol/README.md) (daemon, CLI & Plasma tray widget; EC `auto` default) |
| `--links-only` | Only symlink configs (skips packages, font, Google Drive, LibreOffice, `chsh`, KDE & fan control) |
| `--no-packages` | Skip package manager installs |
| `--no-font` | Skip downloading JetBrainsMono Nerd Font |
| `--no-gdrive` | Skip Google Drive `rclone` mount & bookmark setup |
| `--no-libreoffice` | Skip LibreOffice Microsoft 365 Dark theme & defaults |
| `--theme <name>` | Pick a Hololive VTuber theme non-interactively (`fauna`, `suisei`, `gura`, `calli`, `ina`, `miko`, `pekora`, `kronii`) |
| `--no-theme` | Skip the interactive Hololive VTuber theme selection prompt |
| `--no-shell` | Skip changing default login shell to `fish` |
| `--dry-run` | Preview all actions without modifying anything |
| `-h`, `--help` | Show usage help |

> Backwards-compatible aliases `--with-kde`, `--with-inputactions`, `--with-fancontrol`, and `--with-t480` are accepted. Existing files at target paths are automatically backed up with a `.bak.<timestamp>` suffix before symlinking or replacing.

---

## Repository Layout

```text
thinkpad/
├── AGENTS.md                  # Repo workflow rules & KDE Plasma 6 guardrails
├── report.md                  # Dated engineering diary & compiled module notes
├── install.sh                 # Main cross-distro installer
├── kitty/kitty.conf           # Kitty terminal config (font, transparency, cursor trail, tabs)
├── fish/config.fish           # Fish shell config (Hololive theme defaults, live `theme` wrapper, fzf, aliases, hooks)
├── starship/starship.toml     # Starship prompt config
├── fastfetch/config.jsonc     # Fastfetch compact greeting & battery module (truecolor-synced via active theme)
├── bat/config                 # bat pager theme (`ansi`) & italic text
├── btop/                      # btop config + dual-battery/signed-wattage patch & builder (`build-btop.sh`)
├── git/gitconfig              # Portable Git defaults (`~/.gitconfig.local` for identity)
├── gh/config.yml              # Portable GitHub CLI defaults (no tokens)
├── tmux/tmux.conf             # tmux config (splits, mouse, Wayland/X11 clipboard, theme hook)
├── yazi/yazi.toml             # Yazi terminal file manager config
├── themes/                    # Interactive Hololive VTuber theme switcher & palettes (see themes/README.md)
├── nano/nanorc                # Nano editor config (line numbers, syntax, 4-space tabs)
├── gdrive/                    # Credential-free Google Drive rclone setup (see gdrive/README.md)
├── firefox/                   # Curated, site-safe Firefox user.js defaults (see firefox/README.md)
├── libreoffice/               # Microsoft 365 Dark theme, Office defaults & Drive fixes (see libreoffice/README.md)
├── kde/                       # KDE Plasma 6 preferences (see kde/README.md)
└── thinkpad/                  # ThinkPad tooling (see thinkpad/README.md)
    ├── fancontrol/            # Safe fan control daemon, CLI & Plasma 6 tray widget
    ├── hibernate/             # Opt-in Btrfs swapfile hibernate setup & plasmalogin polkit rule
    ├── power-profile-guard/   # Opt-in AC-unplug guard dropping performance -> balanced on battery
    └── system-tweaks/         # Opt-in Fedora host tweaks (RPM Fusion, DoT, boot, ZRAM, journald, MAC rand)
```

---

## Core Symlinked Configs

All configs include inline `# Toggle:` comments for quick adjustments.

| Component | Source | Target | Notes |
| :--- | :--- | :--- | :--- |
| **Kitty** | `kitty/kitty.conf` | `~/.config/kitty/kitty.conf` | Reload live with `Ctrl+Shift+F5` |
| **Fish** | `fish/config.fish` | `~/.config/fish/config.fish` | Reload live with `reload` |
| **Starship** | `starship/starship.toml` | `~/.config/starship.toml` | Prompt symbols, git & language status |
| **Fastfetch** | `fastfetch/config.jsonc` | `~/.config/fastfetch/config.jsonc` | Compact system & battery card |
| **bat** | `bat/config` | `~/.config/bat/config` | Uses Kitty's ANSI palette |
| **btop** | `btop/btop.conf` + `btop/patches/dual-battery.patch` | `~/.config/btop/btop.conf` + `~/.local/bin/btop` | Uses active Hololive VTuber theme (`hololive-active.theme`), combined `BAT0`+`BAT1` %, active battery label (`BAT0`/`BAT1`), and signed `+/-` total wattage |
| **Nano** | `nano/nanorc` | `~/.config/nano/nanorc` | Syntax highlighting, line numbers, 4-space tabs |
| **Git** | `git/gitconfig` | `~/.config/git/config` | Put identity (`user.name`/`user.email`) in `~/.gitconfig.local`; includes themed `delta` config |
| **GitHub CLI** | `gh/config.yml` | `~/.config/gh/config.yml` | Portable defaults (HTTPS, `bat` pager, no tokens) |
| **tmux** | `tmux/tmux.conf` | `~/.config/tmux/tmux.conf` | `Prefix+\|`/`-` splits, `Alt+Arrows`, `wl-copy`, Fish shell |
| **Yazi** | `yazi/yazi.toml` | `~/.config/yazi/yazi.toml` | Terminal file manager (`y` wrapper in Fish cds on exit) |

**Core packages installed by `install.sh`:** `kitty`, `fish`, `git`, `curl`, `unzip`, `fontconfig`, `bat`, `btop`, `fastfetch`, `fzf`, `eza`, `zoxide`, `starship`, `rclone`, `fuse3`, `tmux`, `ripgrep`, `fd`, `jq`, `git-delta` (plus `lazygit` & `yazi` when available in your distro repos; `yazi`/`ya`, `starship`, and `zoxide` fall back to official releases in `~/.local/bin/`), plus **JetBrainsMono Nerd Font** in `~/.local/share/fonts/JetBrainsMonoNerdFont/`.

---

## Hololive Theme Palettes

![Hololive VTuber Dark Palettes](themes/palette-gallery.svg)

Switch anytime with `theme <id>` (see [`themes/README.md`](themes/README.md)). Regenerate after palette edits with `python3 themes/generate-palette-gallery.py`.

---

## Module Guides

- **[Hololive VTuber Themes (`themes/`)](themes/README.md)** — interactive dark-mode color palette switcher covering Kitty, Fish, Starship, Fastfetch, btop, tmux, git-delta, Yazi, Lazygit, KDE Plasma 6 color scheme/panel overlay/GTK/Breeze outlines, `AndromedaLauncher` gradients, and desktop/lock/login screen wallpapers. *(Prompts during `./install.sh`; switch anytime with `theme`.)*
- **[Google Drive (`gdrive/`)](gdrive/README.md)** — `rclone` mount (`~/GoogleDrive`), OAuth login, Nautilus/Dolphin bookmarks, and LibreOffice Drive notes. *(On by default; skip with `--no-gdrive`.)*
- **[LibreOffice (`libreoffice/`)](libreoffice/README.md)** — custom `Microsoft 365 Dark` theme, Tabbed Ribbon, `.docx`/`.xlsx`/`.pptx` defaults, `Calibri` (`Carlito`), `Excel A1` syntax, and Drive lock/temp fixes. *(On by default; skip with `--no-libreoffice`.)*
- **[KDE Plasma 6 (`kde/`)](kde/README.md)** — Breeze Dark look & feel, KWin tiling, Windows 11 shortcuts, InputActions gestures, custom plasmoids, wallpapers, and `--save` snapshotting. *(On by default; skip with `--no-kde`.)*
- **[ThinkPad Tooling (`thinkpad/`)](thinkpad/README.md)** — safe fan control daemon/CLI/widget ([`fancontrol/`](thinkpad/fancontrol/README.md)), opt-in Btrfs hibernation setup ([`hibernate/`](thinkpad/hibernate/README.md)), opt-in AC-unplug power-profile guard ([`power-profile-guard/`](thinkpad/power-profile-guard/README.md)), and opt-in Fedora host tweaks ([`system-tweaks/`](thinkpad/system-tweaks/README.md)). *(Fan control on by default; skip with `--no-fancontrol`. Other modules are opt-in.)*
- **[Firefox (`firefox/`)](firefox/README.md)** — curated, site-safe `user.js` locking in VA-API HW video decode, XDG file picker, and disabling telemetry/Pocket/sponsored noise.
