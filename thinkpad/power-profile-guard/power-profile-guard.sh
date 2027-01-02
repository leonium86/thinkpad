#!/usr/bin/env bash
set -euo pipefail

# Switch power profile from 'performance' / 'throughput-performance' back to
# 'balanced' when running on battery so the CPU does not stay pinned at high
# clocks after unplugging or rebooting on battery.

AC_ONLINE=""
for ps in /sys/class/power_supply/*; do
    [ -r "$ps/type" ] && [ -r "$ps/online" ] || continue
    if [ "$(cat "$ps/type")" = "Mains" ]; then
        AC_ONLINE="$(cat "$ps/online")"
        if [ "$AC_ONLINE" = "1" ]; then
            break
        fi
    fi
done

if [ "$AC_ONLINE" != "0" ]; then
    exit 0
fi

ACTIVE_PPD=""
if command -v busctl >/dev/null 2>&1; then
    ACTIVE_PPD="$(busctl get-property \
        org.freedesktop.UPower.PowerProfiles \
        /org/freedesktop/UPower/PowerProfiles \
        org.freedesktop.UPower.PowerProfiles \
        ActiveProfile 2>/dev/null | awk -F'"' '{print $2}' || true)"
fi

ACTIVE_TUNED=""
if command -v tuned-adm >/dev/null 2>&1; then
    ACTIVE_TUNED="$(tuned-adm active 2>/dev/null | sed -n 's/^Current active profile: //p' || true)"
fi

if [ "$ACTIVE_PPD" = "performance" ] || [ "$ACTIVE_TUNED" = "throughput-performance" ]; then
    if command -v busctl >/dev/null 2>&1 && busctl set-property \
        org.freedesktop.UPower.PowerProfiles \
        /org/freedesktop/UPower/PowerProfiles \
        org.freedesktop.UPower.PowerProfiles \
        ActiveProfile s "balanced" 2>/dev/null; then
        logger -t power-profile-guard "On battery with performance profile; switched ActiveProfile to balanced."
    elif command -v tuned-adm >/dev/null 2>&1 && tuned-adm profile balanced 2>/dev/null; then
        logger -t power-profile-guard "On battery with throughput-performance; switched tuned to balanced."
    else
        logger -t power-profile-guard -p user.warning "On battery with performance profile, but failed to switch to balanced."
        exit 1
    fi
fi
