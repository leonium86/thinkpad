#!/usr/bin/env python3
"""Generate an SVG swatch gallery from themes/palettes/*.env (stdlib only)."""

from __future__ import annotations

import argparse
import html
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PALETTES_DIR = REPO_ROOT / "themes" / "palettes"
DEFAULT_OUT = REPO_ROOT / "themes" / "palette-gallery.svg"
THEME_ORDER = ["fauna", "suisei", "gura", "calli", "ina", "miko", "pekora", "kronii"]

SWATCH_KEYS = [
    ("BG", "BG"),
    ("SURF", "SURFACE"),
    ("PRI", "PRIMARY"),
    ("SEC", "SECONDARY"),
    ("TER", "TERTIARY"),
    ("OK", "OK"),
    ("WARN", "WARN"),
    ("ERR", "ERR"),
]


def parse_palette(path: pathlib.Path) -> dict[str, str]:
    kv: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip().strip('"').strip("'")
    return kv


def rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def lum(hex_color: str) -> float:
    def ch(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = rgb(hex_color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def load_palettes() -> list[dict[str, str]]:
    by_id: dict[str, dict[str, str]] = {}
    for p in sorted(PALETTES_DIR.glob("*.env")):
        kv = parse_palette(p)
        by_id[p.stem] = kv
    ordered = [by_id[k] for k in THEME_ORDER if k in by_id]
    extras = [by_id[k] for k in sorted(by_id) if k not in THEME_ORDER]
    return ordered + extras


def render_svg(palettes: list[dict[str, str]]) -> str:
    cols = 2
    card_w = 420
    card_h = 152
    gap_x = 20
    gap_y = 18
    pad = 24
    header_h = 54
    rows = (len(palettes) + cols - 1) // cols
    total_w = pad * 2 + cols * card_w + (cols - 1) * gap_x
    total_h = pad * 2 + header_h + rows * card_h + (rows - 1) * gap_y

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Hololive VTuber Theme Palettes">',
        "  <defs>",
    ]

    for kv in palettes:
        tid = html.escape(kv["THEME_ID"])
        ga, gb, gc = kv["GRAD_A"], kv["GRAD_B"], kv["GRAD_C"]
        lines.extend([
            f'    <linearGradient id="grad-{tid}" x1="0%" y1="0%" x2="100%" y2="0%">',
            f'      <stop offset="0%" stop-color="{ga}"/>',
            f'      <stop offset="50%" stop-color="{gb}"/>',
            f'      <stop offset="100%" stop-color="{gc}"/>',
            "    </linearGradient>",
        ])

    lines.extend([
        "  </defs>",
        f'  <rect width="{total_w}" height="{total_h}" rx="16" fill="#0d1117"/>',
        f'  <rect x="0.5" y="0.5" width="{total_w - 1}" height="{total_h - 1}" rx="15.5" fill="none" stroke="#263041"/>',
        f'  <text x="{pad}" y="{pad + 22}" fill="#e6edf3" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif" font-size="20" font-weight="700">Hololive VTuber Dark Palettes</text>',
        f'  <text x="{pad}" y="{pad + 42}" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5">{len(palettes)} dark-mode themes generated from themes/palettes/*.env · switch with theme &lt;id&gt;</text>',
    ])

    for idx, kv in enumerate(palettes):
        col = idx % cols
        row = idx // cols
        x = pad + col * (card_w + gap_x)
        y = pad + header_h + row * (card_h + gap_y)
        tid = html.escape(kv["THEME_ID"])
        name = html.escape(kv["THEME_NAME"])
        sub = html.escape(kv["THEME_SUBTITLE"])
        bg = kv["BG"]
        fg = kv["FG"]
        muted = kv["MUTED"]
        primary = kv["PRIMARY"]
        sel = kv["SEL"]
        fg_bg = contrast(fg, bg)
        dim_bg = contrast(kv["DIM"], bg)

        lines.extend([
            f'  <g transform="translate({x}, {y})">',
            f'    <rect width="{card_w}" height="{card_h}" rx="12" fill="{bg}" stroke="{sel}" stroke-width="1.5"/>',
            f'    <rect x="0" y="0" width="{card_w}" height="6" rx="3" fill="url(#grad-{tid})"/>',
            f'    <text x="16" y="32" fill="{fg}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif" font-size="15.5" font-weight="700">{name}</text>',
            f'    <rect x="{card_w - 16 - len(tid) * 7.2 - 14:.1f}" y="16" width="{len(tid) * 7.2 + 14:.1f}" height="20" rx="10" fill="{kv["SURFACE"]}" stroke="{primary}" stroke-opacity="0.6"/>',
            f'    <text x="{card_w - 16 - (len(tid) * 7.2 + 14) / 2:.1f}" y="30" text-anchor="middle" fill="{primary}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600">{tid}</text>',
            f'    <text x="16" y="50" fill="{muted}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif" font-size="11.5">{sub}</text>',
        ])

        swatch_w = 42
        swatch_h = 34
        swatch_gap = 7
        sx0 = 16
        sy0 = 66
        for s_idx, (label, key) in enumerate(SWATCH_KEYS):
            sx = sx0 + s_idx * (swatch_w + swatch_gap)
            color = kv[key]
            lines.extend([
                f'    <rect x="{sx}" y="{sy0}" width="{swatch_w}" height="{swatch_h}" rx="6" fill="{color}" stroke="#ffffff" stroke-opacity="0.14"/>',
                f'    <text x="{sx + swatch_w / 2:.1f}" y="{sy0 + swatch_h + 13}" text-anchor="middle" fill="{muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="8.8">{label}</text>',
                f'    <text x="{sx + swatch_w / 2:.1f}" y="{sy0 + swatch_h + 24}" text-anchor="middle" fill="{fg}" fill-opacity="0.8" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="7.8">{color}</text>',
            ])

        lines.extend([
            f'    <text x="16" y="{card_h - 11}" fill="{muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">FG/BG {fg_bg:.1f}:1  ·  DIM/BG {dim_bg:.2f}:1</text>',
            f'    <text x="{card_w - 16}" y="{card_h - 11}" text-anchor="end" fill="{primary}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10">PRIMARY {primary}</text>',
            "  </g>",
        ])

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if the generated SVG differs from the file on disk.",
    )
    args = parser.parse_args()

    palettes = load_palettes()
    if not palettes:
        print(f"No palettes found in {PALETTES_DIR}", file=sys.stderr)
        return 1

    svg = render_svg(palettes)
    if args.check:
        if not args.output.is_file():
            print(f"Missing palette gallery: {args.output}", file=sys.stderr)
            return 1
        current = args.output.read_text(encoding="utf-8")
        if current != svg:
            print(
                f"Palette gallery is out of date: {args.output}\n"
                "Regenerate with: python3 themes/generate-palette-gallery.py",
                file=sys.stderr,
            )
            return 1
        print(f"OK ({args.output.relative_to(REPO_ROOT)}, {len(palettes)} palettes)")
        return 0

    args.output.write_text(svg, encoding="utf-8")
    print(f"Wrote {args.output} ({len(palettes)} palettes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
