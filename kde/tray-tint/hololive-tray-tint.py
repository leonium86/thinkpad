#!/usr/bin/env python3
"""Universal StatusNotifierItem tray icon tint proxy for Hololive themes.

Watches org.kde.StatusNotifierWatcher for third-party tray icons (e.g. Discord,
Slack, Spotify, Telegram, Vesktop, Steam, or any future app that passes a raw
IconPixmap or non-symbolic icon), re-tints monochrome/light pixels to the active
Hololive theme's PRIMARY color while preserving colorful notification badges
(such as Discord's red unread dot), and exposes a mirror StatusNotifierItem
that forwards Activate, SecondaryActivate, ContextMenu, Scroll, and dbusmenu
calls straight through to the real application.

Original mirrored item IDs are hidden from org.kde.plasma.systemtray via
`disabledStatusNotifiers` while mirrored, and restored cleanly on exit.
"""

from __future__ import annotations

import ast
import colorsys
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib
try:
    from gi.repository import GLibUnix
except ImportError:
    GLibUnix = None

WATCHER_BUS = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"
SNI_IFACE = "org.kde.StatusNotifierItem"
MENU_IFACE = "com.canonical.dbusmenu"
PROPS_IFACE = "org.freedesktop.DBus.Properties"

CURRENT_THEME_FILE = Path.home() / ".config" / "dotfiles-theme" / "current"
STATE_FILE = Path.home() / ".cache" / "hololive-tray-tint-hidden.json"
MIRROR_ID_PREFIX = "hololive_tint_"

# Skip built-in Plasma / KDE symbolic items that already follow hololive-active
SKIP_ID_PREFIXES = (
    MIRROR_ID_PREFIX,
    "org.kde.",
    "org.thinkpad.",
    "kded",
    "plasmashell",
)
SKIP_IDS = {
    "Xwayland Video Bridge",
    "KMix",
    "kwalletmanager",
}


def find_palettes_dir() -> Path:
    candidates: list[Path] = []
    dotfiles_env = os.environ.get("DOTFILES_DIR", "").strip()
    if dotfiles_env:
        candidates.append(Path(dotfiles_env) / "themes" / "palettes")
    candidates.extend([
        Path.home() / "thinkpad" / "themes" / "palettes",
        Path(__file__).resolve().parent.parent.parent / "themes" / "palettes",
    ])
    for c in candidates:
        if c.is_dir():
            return c
    return candidates[0]


def load_active_primary() -> str:
    default_hex = "#2dd4bf"
    if not CURRENT_THEME_FILE.exists():
        return default_hex
    try:
        theme_id = CURRENT_THEME_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return default_hex
    if not theme_id:
        return default_hex
    env_file = find_palettes_dir() / f"{theme_id}.env"
    if not env_file.exists():
        return default_hex
    try:
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("PRIMARY="):
                val = s.split("=", 1)[1].strip().strip('"').strip("'")
                if re.match(r"^#[0-9a-fA-F]{6}$", val):
                    return val
    except OSError:
        pass
    return default_hex


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


_MISSING = object()


def load_icon_file_argb32(path: Path) -> list[tuple[int, int, bytes]]:
    """Load an icon image file into a single (w, h, ARGB32 bytes) pixmap tuple."""
    if not path.is_file():
        return []
    # Prefer Pillow for raster formats (PNG, etc.)
    try:
        from PIL import Image

        with Image.open(path) as im:
            rgba = im.convert("RGBA")
            w, h = rgba.size
            raw = rgba.tobytes()
        argb = bytearray(len(raw))
        argb[0::4] = raw[3::4]
        argb[1::4] = raw[0::4]
        argb[2::4] = raw[1::4]
        argb[3::4] = raw[2::4]
        return [(w, h, bytes(argb))]
    except Exception:
        pass
    # Fallback to GdkPixbuf (supports SVG as well as raster formats)
    try:
        import gi

        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf

        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 48, 48, True)
        if not pb.get_has_alpha():
            pb = pb.add_alpha(False, 0, 0, 0)
        w, h = pb.get_width(), pb.get_height()
        rowstride = pb.get_rowstride()
        raw = pb.get_pixels()
        argb = bytearray(w * h * 4)
        for y in range(h):
            src_row = y * rowstride
            dst_row = y * w * 4
            argb[dst_row : dst_row + w * 4 : 4] = raw[src_row + 3 : src_row + w * 4 : 4]
            argb[dst_row + 1 : dst_row + w * 4 : 4] = raw[src_row : src_row + w * 4 : 4]
            argb[dst_row + 2 : dst_row + w * 4 : 4] = raw[src_row + 1 : src_row + w * 4 : 4]
            argb[dst_row + 3 : dst_row + w * 4 : 4] = raw[src_row + 2 : src_row + w * 4 : 4]
        return [(w, h, bytes(argb))]
    except Exception:
        return []


def resolve_icon_name_pixmaps(icon_name: str, icon_theme_path: str) -> list[tuple[int, int, bytes]]:
    """Resolve an SNI IconName + IconThemePath (e.g. Steam's steam_tray_mono) to ARGB32 pixmaps."""
    name = icon_name.strip()
    if not name or name.endswith("-symbolic"):
        return []
    p = Path(name)
    if p.is_absolute():
        return load_icon_file_argb32(p)
    base_dir = Path(icon_theme_path.strip()) if icon_theme_path.strip() else None
    if base_dir is None or not base_dir.is_dir():
        return []
    exts = (".png", ".svg", ".xpm")
    candidates: list[Path] = []
    for ext in exts:
        candidates.append(base_dir / f"{name}{ext}")
    for sub in ("48x48/status", "32x32/status", "24x24/status", "scalable/status", "apps"):
        for ext in exts:
            candidates.append(base_dir / sub / f"{name}{ext}")
    for cand in candidates:
        if cand.is_file():
            pixmaps = load_icon_file_argb32(cand)
            if pixmaps:
                return pixmaps
    return []


def get_item_pixmaps(
    props_iface: dbus.Interface,
    pixmap_prop: str,
    name_prop: str,
    default: Any = _MISSING,
) -> Any:
    """Read SNI pixmaps from pixmap_prop, falling back to name_prop + IconThemePath."""
    pm_val = safe_get_prop(props_iface, SNI_IFACE, pixmap_prop, _MISSING)
    if pm_val is not _MISSING:
        extracted = extract_pixmaps(pm_val)
        if extracted:
            return extracted
    name_val = safe_get_prop(props_iface, SNI_IFACE, name_prop, _MISSING)
    if name_val is not _MISSING and str(name_val).strip():
        theme_path = str(safe_get_prop(props_iface, SNI_IFACE, "IconThemePath", "") or "")
        resolved = resolve_icon_name_pixmaps(str(name_val), theme_path)
        if resolved:
            return resolved
    return default


def is_monochrome_icon(pixmaps: list[tuple[int, int, bytes]]) -> bool:
    """Return True if the icon has meaningful bright/neutral silhouette pixels."""
    if not pixmaps:
        return False
    w, h, data = max(pixmaps, key=lambda p: p[0] * p[1])
    total_opaque = 0
    neutral_bright = 0
    for i in range(0, len(data) - 3, 4):
        a, r, g, b = data[i], data[i + 1], data[i + 2], data[i + 3]
        if a < 96:
            continue
        total_opaque += 1
        _, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if sat < 0.25 and val > 0.35:
            neutral_bright += 1
    if total_opaque == 0:
        return False
    # Discord with unread badge is ~60% white, ~20% red dot -> matches cleanly!
    return (neutral_bright / total_opaque) >= 0.30


def tint_pixmap_argb32(
    data: bytes, target_rgb: tuple[int, int, int]
) -> bytes:
    """Tint neutral/light pixels to target_rgb while preserving colorful badges."""
    tr, tg, tb = target_rgb
    out = bytearray(len(data))
    for i in range(0, len(data) - 3, 4):
        a, r, g, b = data[i], data[i + 1], data[i + 2], data[i + 3]
        if a == 0:
            continue
        _, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if sat < 0.28 and val > 0.20:
            # Neutral silhouette / anti-aliased edge -> tint to theme primary!
            # Scale slightly by pixel brightness so shading stays crisp.
            scale = min(1.0, val)
            nr = int(round(tr * scale))
            ng = int(round(tg * scale))
            nb = int(round(tb * scale))
            out[i] = a
            out[i + 1] = nr
            out[i + 2] = ng
            out[i + 3] = nb
        else:
            # Preserve colorful notification dots (e.g. Discord unread red) & dark cutouts
            out[i] = a
            out[i + 1] = r
            out[i + 2] = g
            out[i + 3] = b
    return bytes(out)


def to_dbus_pixmaps(
    pixmaps: list[tuple[int, int, bytes]], target_rgb: tuple[int, int, int]
) -> dbus.Array:
    arr = []
    for w, h, data in pixmaps:
        tinted = tint_pixmap_argb32(data, target_rgb)
        arr.append(
            dbus.Struct(
                (dbus.Int32(w), dbus.Int32(h), dbus.Array(tinted, signature="y")),
                signature="iiay",
            )
        )
    return dbus.Array(arr, signature="(iiay)")


def plasma_set_disabled_ids(hidden_ids: set[str], orig_disabled: set[str]) -> None:
    """Update systemtray disabledStatusNotifiers cleanly via PlasmaShell D-Bus."""
    merged = sorted(orig_disabled | hidden_ids)
    # Build JS array literal safely
    items_js = ", ".join(json.dumps(x) for x in merged)
    js = f"""
var ps = panels();
for (var i = 0; i < ps.length; i++) {{
    var ws = ps[i].widgets("org.kde.plasma.systemtray");
    for (var j = 0; j < ws.length; j++) {{
        var w = ws[j];
        w.currentConfigGroup = ["General"];
        w.writeConfig("disabledStatusNotifiers", [{items_js}]);
        w.reloadConfig();
    }}
}}
"""
    try:
        subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.kde.plasmashell",
                "--object-path",
                "/PlasmaShell",
                "--method",
                "org.kde.PlasmaShell.evaluateScript",
                js,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
    except Exception:
        pass


def plasma_get_disabled_ids() -> tuple[set[str], bool]:
    """Return (disabled_ids, ok) from PlasmaShell's systemtray config."""
    js = """
var out = [];
var ps = panels();
for (var i = 0; i < ps.length; i++) {
    var ws = ps[i].widgets("org.kde.plasma.systemtray");
    for (var j = 0; j < ws.length; j++) {
        var w = ws[j];
        w.currentConfigGroup = ["General"];
        var v = w.readConfig("disabledStatusNotifiers", "");
        if (v) out.push(v);
    }
}
print(out.join(","));
"""
    try:
        res = subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.kde.plasmashell",
                "--object-path",
                "/PlasmaShell",
                "--method",
                "org.kde.PlasmaShell.evaluateScript",
                js,
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode != 0:
            return set(), False
        raw = res.stdout.strip()
        if not raw:
            return set(), False
        val = ""
        try:
            parsed = ast.literal_eval(raw)
            if isinstance(parsed, tuple) and parsed and isinstance(parsed[0], str):
                val = parsed[0]
        except (SyntaxError, ValueError):
            m = re.search(r"""\((['"])(.*)\1,\)""", raw, re.DOTALL)
            if m:
                val = m.group(2)
        if val.strip():
            return {s.strip() for s in val.split(",") if s.strip()}, True
        return set(), True
    except Exception:
        return set(), False


def parse_sni_service(service_str: str) -> tuple[str, str]:
    if "/" in service_str:
        idx = service_str.index("/")
        return service_str[:idx], service_str[idx:]
    return service_str, "/StatusNotifierItem"


def safe_get_prop(props_iface: dbus.Interface, iface: str, name: str, default: Any = None) -> Any:
    try:
        return props_iface.Get(iface, name)
    except dbus.DBusException:
        return default


def extract_pixmaps(raw_val: Any) -> list[tuple[int, int, bytes]]:
    out: list[tuple[int, int, bytes]] = []
    if not raw_val:
        return out
    try:
        for item in raw_val:
            w, h, data = int(item[0]), int(item[1]), bytes(item[2])
            if w > 0 and h > 0 and len(data) == w * h * 4:
                out.append((w, h, data))
    except Exception:
        pass
    return out


class MenuProxy(dbus.service.Object):
    """Transparent com.canonical.dbusmenu proxy forwarding to the real app."""

    def __init__(
        self,
        conn: dbus.connection.Connection,
        object_path: str,
        remote_bus: dbus.SessionBus,
        remote_service: str,
        remote_menu_path: str,
    ) -> None:
        super().__init__(conn, object_path)
        self.remote_bus = remote_bus
        self.remote_service = remote_service
        self.remote_menu_path = remote_menu_path
        self._matches: list[Any] = []
        self._connect_signals()

    def _remote(self) -> dbus.Interface:
        obj = self.remote_bus.get_object(self.remote_service, self.remote_menu_path, introspect=False)
        return dbus.Interface(obj, MENU_IFACE)

    def _remote_props(self) -> dbus.Interface:
        obj = self.remote_bus.get_object(self.remote_service, self.remote_menu_path, introspect=False)
        return dbus.Interface(obj, PROPS_IFACE)

    def _connect_signals(self) -> None:
        try:
            self._matches.append(
                self.remote_bus.add_signal_receiver(
                    self._on_items_updated,
                    signal_name="ItemsPropertiesUpdated",
                    dbus_interface=MENU_IFACE,
                    bus_name=self.remote_service,
                    path=self.remote_menu_path,
                )
            )
            self._matches.append(
                self.remote_bus.add_signal_receiver(
                    self._on_layout_updated,
                    signal_name="LayoutUpdated",
                    dbus_interface=MENU_IFACE,
                    bus_name=self.remote_service,
                    path=self.remote_menu_path,
                )
            )
        except Exception:
            pass

    def cleanup(self) -> None:
        for m in self._matches:
            try:
                m.remove()
            except Exception:
                pass
        self._matches.clear()
        try:
            self.remove_from_connection()
        except Exception:
            pass

    def _on_items_updated(self, updated: Any, removed: Any) -> None:
        try:
            self.ItemsPropertiesUpdated(updated, removed)
        except Exception:
            pass

    def _on_layout_updated(self, revision: Any, parent: Any) -> None:
        try:
            self.LayoutUpdated(revision, parent)
        except Exception:
            pass

    @dbus.service.signal(dbus_interface=MENU_IFACE, signature="a(ia{sv})a(ias)")
    def ItemsPropertiesUpdated(self, updated_props, removed_props):
        pass

    @dbus.service.signal(dbus_interface=MENU_IFACE, signature="ui")
    def LayoutUpdated(self, revision, parent):
        pass

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="iias", out_signature="u(ia{sv}av)")
    def GetLayout(self, parent_id, recursion_depth, property_names):
        return self._remote().GetLayout(parent_id, recursion_depth, property_names)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="aias", out_signature="a(ia{sv})")
    def GetGroupProperties(self, ids, property_names):
        return self._remote().GetGroupProperties(ids, property_names)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="is", out_signature="v")
    def GetProperty(self, id_, name):
        return self._remote().GetProperty(id_, name)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="isvu", out_signature="")
    def Event(self, id_, event_id, data, timestamp):
        self._remote().Event(id_, event_id, data, timestamp)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="a(isvu)", out_signature="ai")
    def EventGroup(self, events):
        return self._remote().EventGroup(events)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="i", out_signature="b")
    def AboutToShow(self, id_):
        return self._remote().AboutToShow(id_)

    @dbus.service.method(dbus_interface=MENU_IFACE, in_signature="ai", out_signature="aiai")
    def AboutToShowGroup(self, ids):
        return self._remote().AboutToShowGroup(ids)

    @dbus.service.method(dbus_interface=PROPS_IFACE, in_signature="ss", out_signature="v")
    def Get(self, interface_name, property_name):
        return self._remote_props().Get(interface_name, property_name)

    @dbus.service.method(dbus_interface=PROPS_IFACE, in_signature="s", out_signature="a{sv}")
    def GetAll(self, interface_name):
        return self._remote_props().GetAll(interface_name)


class MirroredSNI(dbus.service.Object):
    """Mirror StatusNotifierItem published on its own private session bus connection."""

    def __init__(
        self,
        shared_bus: dbus.SessionBus,
        service_key: str,
        bus_name: str,
        orig_path: str,
        orig_id: str,
        target_rgb: tuple[int, int, int],
    ) -> None:
        self.shared_bus = shared_bus
        self.service_key = service_key
        self.remote_bus_name = bus_name
        self.remote_path = orig_path
        self.orig_id = orig_id
        self.target_rgb = target_rgb

        # Dedicated connection so each mirror has its own unique D-Bus name
        self.mirror_conn = dbus.SessionBus(private=True)
        super().__init__(self.mirror_conn, "/StatusNotifierItem")

        self._menu_proxy: MenuProxy | None = None
        self._menu_path = dbus.ObjectPath("/")
        self._matches: list[Any] = []
        self._props: dict[str, Any] = {}

        self._setup_menu_proxy()
        self.refresh_all_props()
        self._connect_signals()

        # Register mirror with Plasma's StatusNotifierWatcher
        watcher = self.mirror_conn.get_object(WATCHER_BUS, WATCHER_PATH, introspect=False)
        watcher.RegisterStatusNotifierItem(
            self.mirror_conn.get_unique_name(),
            dbus_interface=WATCHER_BUS,
        )

    def _remote_sni(self) -> dbus.Interface:
        return dbus.Interface(
            self.shared_bus.get_object(self.remote_bus_name, self.remote_path, introspect=False),
            SNI_IFACE,
        )

    def _remote_props(self) -> dbus.Interface:
        return dbus.Interface(
            self.shared_bus.get_object(self.remote_bus_name, self.remote_path, introspect=False),
            PROPS_IFACE,
        )

    def _setup_menu_proxy(self) -> None:
        rp = self._remote_props()
        menu_path = safe_get_prop(rp, SNI_IFACE, "Menu", None)
        if menu_path and str(menu_path) != "/":
            self._menu_proxy = MenuProxy(
                self.mirror_conn,
                "/MenuBar",
                self.shared_bus,
                self.remote_bus_name,
                str(menu_path),
            )
            self._menu_path = dbus.ObjectPath("/MenuBar")

    def _connect_signals(self) -> None:
        for sig, cb in (
            ("NewIcon", self._on_new_icon),
            ("NewAttentionIcon", self._on_new_attention_icon),
            ("NewOverlayIcon", self._on_new_overlay_icon),
            ("NewStatus", self._on_new_status),
            ("NewTitle", self._on_new_title),
            ("NewToolTip", self._on_new_tooltip),
        ):
            try:
                self._matches.append(
                    self.shared_bus.add_signal_receiver(
                        cb,
                        signal_name=sig,
                        dbus_interface=SNI_IFACE,
                        bus_name=self.remote_bus_name,
                        path=self.remote_path,
                    )
                )
            except Exception:
                pass

    def refresh_all_props(self) -> None:
        rp = self._remote_props()
        raw_icon = get_item_pixmaps(rp, "IconPixmap", "IconName", [])
        raw_attn = get_item_pixmaps(rp, "AttentionIconPixmap", "AttentionIconName", [])
        raw_ovl = get_item_pixmaps(rp, "OverlayIconPixmap", "OverlayIconName", [])

        tooltip_raw = safe_get_prop(rp, SNI_IFACE, "ToolTip", None)
        if tooltip_raw is None:
            tooltip = dbus.Struct(
                (dbus.String(""), dbus.Array([], signature="(iiay)"), dbus.String(""), dbus.String("")),
                signature="sa(iiay)ss",
            )
        else:
            tooltip = tooltip_raw

        self._props = {
            "Category": dbus.String(str(safe_get_prop(rp, SNI_IFACE, "Category", "ApplicationStatus"))),
            "Id": dbus.String(MIRROR_ID_PREFIX + self.orig_id),
            "Title": dbus.String(str(safe_get_prop(rp, SNI_IFACE, "Title", self.orig_id))),
            "Status": dbus.String(str(safe_get_prop(rp, SNI_IFACE, "Status", "Active"))),
            "WindowId": dbus.UInt32(int(safe_get_prop(rp, SNI_IFACE, "WindowId", 0))),
            "ItemIsMenu": dbus.Boolean(bool(safe_get_prop(rp, SNI_IFACE, "ItemIsMenu", False))),
            "IconName": dbus.String(""),
            "IconPixmap": to_dbus_pixmaps(raw_icon, self.target_rgb),
            "OverlayIconName": dbus.String(""),
            "OverlayIconPixmap": to_dbus_pixmaps(raw_ovl, self.target_rgb),
            "AttentionIconName": dbus.String(""),
            "AttentionIconPixmap": to_dbus_pixmaps(raw_attn, self.target_rgb),
            "AttentionMovieName": dbus.String(""),
            "ToolTip": tooltip,
            "Menu": self._menu_path,
        }

    def update_theme(self, target_rgb: tuple[int, int, int]) -> None:
        if target_rgb == self.target_rgb:
            return
        self.target_rgb = target_rgb
        try:
            self.refresh_all_props()
            self._props["Menu"] = self._menu_path
            self.NewIcon()
            self.NewAttentionIcon()
            self.NewOverlayIcon()
        except Exception:
            pass

    def _on_new_icon(self) -> None:
        try:
            raw = get_item_pixmaps(self._remote_props(), "IconPixmap", "IconName", _MISSING)
            if raw is _MISSING:
                return
            if raw:
                self._props["IconPixmap"] = to_dbus_pixmaps(raw, self.target_rgb)
                self.NewIcon()
        except Exception:
            pass

    def _on_new_attention_icon(self) -> None:
        try:
            raw = get_item_pixmaps(self._remote_props(), "AttentionIconPixmap", "AttentionIconName", _MISSING)
            if raw is _MISSING:
                return
            self._props["AttentionIconPixmap"] = to_dbus_pixmaps(raw, self.target_rgb)
            self.NewAttentionIcon()
        except Exception:
            pass

    def _on_new_overlay_icon(self) -> None:
        try:
            raw = get_item_pixmaps(self._remote_props(), "OverlayIconPixmap", "OverlayIconName", _MISSING)
            if raw is _MISSING:
                return
            self._props["OverlayIconPixmap"] = to_dbus_pixmaps(raw, self.target_rgb)
            self.NewOverlayIcon()
        except Exception:
            pass

    def _on_new_status(self, status: Any) -> None:
        try:
            s = str(status)
            self._props["Status"] = dbus.String(s)
            self.NewStatus(s)
        except Exception:
            pass

    def _on_new_title(self) -> None:
        try:
            self._props["Title"] = dbus.String(str(safe_get_prop(self._remote_props(), SNI_IFACE, "Title", self.orig_id)))
            self.NewTitle()
        except Exception:
            pass

    def _on_new_tooltip(self) -> None:
        try:
            tt = safe_get_prop(self._remote_props(), SNI_IFACE, "ToolTip", None)
            if tt is not None:
                self._props["ToolTip"] = tt
            self.NewToolTip()
        except Exception:
            pass

    def cleanup(self) -> None:
        for m in self._matches:
            try:
                m.remove()
            except Exception:
                pass
        self._matches.clear()
        if self._menu_proxy is not None:
            self._menu_proxy.cleanup()
            self._menu_proxy = None
        try:
            self.remove_from_connection()
        except Exception:
            pass
        try:
            self.mirror_conn.close()
        except Exception:
            pass

    @dbus.service.signal(dbus_interface=SNI_IFACE)
    def NewTitle(self):
        pass

    @dbus.service.signal(dbus_interface=SNI_IFACE)
    def NewIcon(self):
        pass

    @dbus.service.signal(dbus_interface=SNI_IFACE)
    def NewAttentionIcon(self):
        pass

    @dbus.service.signal(dbus_interface=SNI_IFACE)
    def NewOverlayIcon(self):
        pass

    @dbus.service.signal(dbus_interface=SNI_IFACE)
    def NewToolTip(self):
        pass

    @dbus.service.signal(dbus_interface=SNI_IFACE, signature="s")
    def NewStatus(self, status):
        pass

    @dbus.service.method(dbus_interface=SNI_IFACE, in_signature="ii")
    def ContextMenu(self, x, y):
        try:
            self._remote_sni().ContextMenu(x, y)
        except Exception:
            pass

    @dbus.service.method(dbus_interface=SNI_IFACE, in_signature="ii")
    def Activate(self, x, y):
        try:
            self._remote_sni().Activate(x, y)
        except Exception:
            pass

    @dbus.service.method(dbus_interface=SNI_IFACE, in_signature="ii")
    def SecondaryActivate(self, x, y):
        try:
            self._remote_sni().SecondaryActivate(x, y)
        except Exception:
            pass

    @dbus.service.method(dbus_interface=SNI_IFACE, in_signature="is")
    def Scroll(self, delta, orientation):
        try:
            self._remote_sni().Scroll(delta, orientation)
        except Exception:
            pass

    @dbus.service.method(dbus_interface=PROPS_IFACE, in_signature="ss", out_signature="v")
    def Get(self, interface_name, property_name):
        if interface_name == SNI_IFACE and property_name in self._props:
            return self._props[property_name]
        raise dbus.DBusException(
            f"Unknown property {interface_name}.{property_name}",
            name="org.freedesktop.DBus.Error.InvalidArgs",
        )

    @dbus.service.method(dbus_interface=PROPS_IFACE, in_signature="s", out_signature="a{sv}")
    def GetAll(self, interface_name):
        if interface_name == SNI_IFACE:
            return dbus.Dictionary(self._props, signature="sv")
        return dbus.Dictionary({}, signature="sv")


class TrayTintDaemon:
    def __init__(self) -> None:
        self.bus = dbus.SessionBus()
        self.primary_hex = load_active_primary()
        self.target_rgb = hex_to_rgb(self.primary_hex)
        self.mirrors: dict[str, MirroredSNI] = {}
        self._hidden_ids: set[str] = set()
        self.orig_disabled: set[str] = self._load_orig_disabled()
        self.loop = GLib.MainLoop()

        self.bus.add_signal_receiver(
            self._on_registered,
            signal_name="StatusNotifierItemRegistered",
            dbus_interface=WATCHER_BUS,
            path=WATCHER_PATH,
        )
        self.bus.add_signal_receiver(
            self._on_unregistered,
            signal_name="StatusNotifierItemUnregistered",
            dbus_interface=WATCHER_BUS,
            path=WATCHER_PATH,
        )

        add_unix_signal = GLibUnix.signal_add if GLibUnix is not None else GLib.unix_signal_add
        add_unix_signal(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self._on_reload_signal)
        add_unix_signal(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self._on_quit_signal)
        add_unix_signal(GLib.PRIORITY_DEFAULT, signal.SIGINT, self._on_quit_signal)
        GLib.timeout_add_seconds(2, self._poll_theme)
        GLib.idle_add(self._scan_existing)

    def _load_orig_disabled(self) -> set[str]:
        current, _ok = plasma_get_disabled_ids()
        previously_hidden: set[str] = set()
        if STATE_FILE.exists():
            try:
                previously_hidden = set(json.loads(STATE_FILE.read_text(encoding="utf-8")))
            except Exception:
                pass
        self._hidden_ids = previously_hidden
        return current - previously_hidden

    def _save_hidden_state(self) -> None:
        hidden_ids = sorted({m.orig_id for m in self.mirrors.values()})
        try:
            STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
            STATE_FILE.write_text(json.dumps(hidden_ids), encoding="utf-8")
        except OSError:
            pass

    def _sync_plasma_hidden(self) -> None:
        hidden_ids = {m.orig_id for m in self.mirrors.values()}
        current, ok = plasma_get_disabled_ids()
        if ok:
            self.orig_disabled = current - self._hidden_ids
        plasma_set_disabled_ids(hidden_ids, self.orig_disabled)
        self._hidden_ids = set(hidden_ids)
        self._save_hidden_state()

    def _should_mirror(self, service_key: str) -> tuple[bool, str, str, str]:
        if service_key in self.mirrors:
            return False, "", "", ""
        bus_name, obj_path = parse_sni_service(service_key)
        # Skip our own private mirror connections
        if any(m.mirror_conn.get_unique_name() == bus_name for m in self.mirrors.values()):
            return False, "", "", ""
        try:
            rp = dbus.Interface(self.bus.get_object(bus_name, obj_path, introspect=False), PROPS_IFACE)
            orig_id = str(safe_get_prop(rp, SNI_IFACE, "Id", "")).strip()
            if not orig_id or orig_id in SKIP_IDS or orig_id.startswith(SKIP_ID_PREFIXES):
                return False, "", "", ""
            icon_name = str(safe_get_prop(rp, SNI_IFACE, "IconName", "") or "").strip()
            if icon_name.endswith("-symbolic"):
                return False, "", "", ""
            pixmaps = get_item_pixmaps(rp, "IconPixmap", "IconName", [])
            if not is_monochrome_icon(pixmaps):
                return False, "", "", ""
            return True, bus_name, obj_path, orig_id
        except dbus.DBusException:
            return False, "", "", ""

    def _maybe_mirror(self, service_key: str) -> None:
        ok, bus_name, obj_path, orig_id = self._should_mirror(service_key)
        if not ok:
            return
        try:
            mirror = MirroredSNI(self.bus, service_key, bus_name, obj_path, orig_id, self.target_rgb)
            self.mirrors[service_key] = mirror
            self._sync_plasma_hidden()
            print(f"[hololive-tray-tint] Mirrored {orig_id} ({service_key}) -> {self.primary_hex}", flush=True)
        except Exception:
            traceback.print_exc()

    def _scan_existing(self) -> bool:
        try:
            watcher_props = dbus.Interface(
                self.bus.get_object(WATCHER_BUS, WATCHER_PATH, introspect=False),
                PROPS_IFACE,
            )
            items = watcher_props.Get(WATCHER_BUS, "RegisteredStatusNotifierItems")
            for item in items:
                self._maybe_mirror(str(item))
        except dbus.DBusException:
            pass
        return False

    def _on_registered(self, service: Any) -> None:
        s = str(service)
        # Small delay so apps finish populating IconPixmap/Menu properties
        GLib.timeout_add(300, lambda: (self._maybe_mirror(s), False)[1])

    def _on_unregistered(self, service: Any) -> None:
        s = str(service)
        mirror = self.mirrors.pop(s, None)
        if mirror is not None:
            mirror.cleanup()
            self._sync_plasma_hidden()
            print(f"[hololive-tray-tint] Removed mirror for {mirror.orig_id} ({s})", flush=True)

    def _poll_theme(self) -> bool:
        self._reload_theme()
        return True

    def _on_reload_signal(self) -> bool:
        self._reload_theme()
        return True

    def _reload_theme(self) -> None:
        new_hex = load_active_primary()
        if new_hex != self.primary_hex:
            self.primary_hex = new_hex
            self.target_rgb = hex_to_rgb(new_hex)
            print(f"[hololive-tray-tint] Theme updated -> {new_hex}", flush=True)
            for m in list(self.mirrors.values()):
                m.update_theme(self.target_rgb)
            # Re-scan in case previously non-matching items changed
            self._scan_existing()

    def _on_quit_signal(self) -> bool:
        self.shutdown()
        self.loop.quit()
        return False

    def shutdown(self) -> None:
        for m in list(self.mirrors.values()):
            m.cleanup()
        self.mirrors.clear()
        current, ok = plasma_get_disabled_ids()
        if ok:
            self.orig_disabled = current - self._hidden_ids
        plasma_set_disabled_ids(set(), self.orig_disabled)
        self._hidden_ids = set()
        try:
            STATE_FILE.unlink(missing_ok=True)
        except OSError:
            pass
        print("[hololive-tray-tint] Stopped and restored original tray items.", flush=True)

    def run(self) -> None:
        print(f"[hololive-tray-tint] Active (primary={self.primary_hex})", flush=True)
        try:
            self.loop.run()
        finally:
            if self.mirrors:
                self.shutdown()


def main() -> int:
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    TrayTintDaemon().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
