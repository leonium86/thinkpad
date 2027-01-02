# Power Profile Guard (`thinkpad/power-profile-guard/`)

Lightweight zero-daemon guard that automatically switches `tuned-ppd` / `tuned` from **`performance`** (`throughput-performance`) back to **`balanced`** (`balanced-battery`) when AC power is unplugged or the laptop boots on battery.

- Leaves `balanced`, `balanced-battery`, and `power-saver` untouched.
- Only triggers on `Mains` AC unplug (`udev`) and once at boot (`systemd` oneshot).

## Usage

```bash
./thinkpad/power-profile-guard/setup-power-profile-guard.sh --dry-run
sudo ./thinkpad/power-profile-guard/setup-power-profile-guard.sh
sudo ./thinkpad/power-profile-guard/setup-power-profile-guard.sh --uninstall
```
