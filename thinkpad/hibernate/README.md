# ThinkPad Hibernation (`thinkpad/hibernate/`)

Opt-in Btrfs swapfile hibernation setup for Fedora. It is **not** run automatically by [`install.sh`](../../install.sh) because it creates a `/swap` Btrfs subvolume, edits `/etc/fstab`, rebuilds the initramfs, and updates kernel command-line arguments.

By default (`--keep-s3`), it enables hibernation (`CanHibernate=yes`) while keeping standard **S3 (`deep`) sleep** for lid close, suspend key, and KDE PowerDevil — and installs [`10-plasmalogin-no-hibernate.rules`](10-plasmalogin-no-hibernate.rules) so the Plasma login screen cannot accidentally trigger hibernation.

## Files

- [`setup-hibernate.sh`](setup-hibernate.sh) — creates `/swap/swapfile` (`16g`, `NOCOW`, SELinux `swapfile_t`, `pri=0` so `/dev/zram0` at `pri=100` stays preferred), adds dracut's `resume` module, sets `resume=`/`resume_offset=` via `grubby`, installs the `plasmalogin` polkit rule, and configures sleep mode.
- [`10-plasmalogin-no-hibernate.rules`](10-plasmalogin-no-hibernate.rules) — denies `org.freedesktop.login1.hibernate*` only for the `plasmalogin` greeter user, preventing accidental hibernate from keypresses/focus quirks on `plasma-login-greeter` (observed on Plasma 6.8.4) while leaving logged-in desktop Hibernate and `systemctl hibernate` intact.

## Usage

Preview first (no `sudo` required):

```bash
./thinkpad/hibernate/setup-hibernate.sh --dry-run
```

Enable hibernate while keeping S3 sleep as default (recommended):

```bash
sudo ./thinkpad/hibernate/setup-hibernate.sh --keep-s3
```

Other modes:

```bash
# Sleep first (RAM), then hibernate after delay (e.g. 1h, 2h, 90min)
sudo ./thinkpad/hibernate/setup-hibernate.sh --suspend-then-hibernate 1h

# Replace S3 lid/suspend key actions with direct hibernate
sudo ./thinkpad/hibernate/setup-hibernate.sh --replace-s3

# Revert logind/sleep drop-ins back to S3 while keeping hibernate available
sudo ./thinkpad/hibernate/setup-hibernate.sh --revert-sleep
```

Reboot once after initial setup so the kernel loads `resume=` and `resume_offset=`.

## KDE PowerDevil Note

On Plasma 6, `~/.config/powerdevilrc` defaults to **S3 sleep** when absent. If you revert from `--replace-s3` or switch to `--suspend-then-hibernate`, remove `~/.config/powerdevilrc` (or adjust it in System Settings → Power Management) and run:

```bash
systemctl --user restart plasma-powerdevil.service
```

## Quick Verification

```bash
swapon --show
grep -oE 'resume[^ ]*' /proc/cmdline
cat /sys/power/mem_sleep
busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanHibernate
busctl get-property org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager HandleLidSwitch
```
