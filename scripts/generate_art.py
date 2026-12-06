#!/usr/bin/env python3
"""
Deterministic artwork generator for the whiskers-and-wings GitHub organization.

Produces GitHub-CSP-compliant adaptive Light & Dark SVGs (pure vector geometry
matching Sources/WhiskersAndWings/BubblePalette.swift & WingspanArtwork.swift)
plus high-resolution PNG brand assets (org avatar and 1280x640 social previews
featuring the bundled Wingspan-inspired watercolor artwork).
"""

from __future__ import annotations

import base64
import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
BRAND_DIR = ROOT / "brand"
PREVIEW_DIR = ROOT / ".previews"

# Optional sibling app checkout for bundled watercolor PNGs (used for PNG brand cards & org avatar)
DEFAULT_APP_ROOT = ROOT.parent / "whiskers-and-wings"

SERIF = "Georgia, 'New York', 'Iowan Old Style', 'Times New Roman', serif"
SANS = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Helvetica, Arial, sans-serif"


@dataclass(frozen=True)
class Surface:
    canvas_a: str
    canvas_b: str
    card: str
    tint: str
    border: str
    ink: str
    muted: str
    divider: str


@dataclass(frozen=True)
class WorldPalette:
    key: str
    title: str
    companion: str
    species: str
    binomial: str
    stages: str
    subtitle: str
    accent: str
    bg_top: str
    bg_bot: str
    ink: str
    subtle: str
    pill_bg: str
    art_file: str


SURFACES = {
    "light": Surface(
        canvas_a="#f8f4e8",
        canvas_b="#ece5d3",
        card="#fcfaf2",
        tint="#efe9d9",
        border="#d5cbb6",
        ink="#231f1a",
        muted="#5b5449",
        divider="#ded5c2",
    ),
    "dark": Surface(
        canvas_a="#131c17",
        canvas_b="#0c1310",
        card="#1b2620",
        tint="#25332b",
        border="#2f4037",
        ink="#f4efe4",
        muted="#a8b4aa",
        divider="#293830",
    ),
}


def get_worlds(scheme: str) -> list[WorldPalette]:
    dark = scheme == "dark"
    return [
        WorldPalette(
            key="red_panda",
            title="Red Panda Grove",
            companion="Rusty",
            species="Red Panda",
            binomial="Ailurus fulgens",
            stages="Stages 1–10",
            subtitle="Misty bamboo arcs &amp; cozy drops",
            accent="#e88454" if dark else "#b8491f",
            bg_top="#16261d" if dark else "#f7f2e3",
            bg_bot="#0d1813" if dark else "#dfecda",
            ink="#f3efe5" if dark else "#23211a",
            subtle="#b2c2b6" if dark else "#495447",
            pill_bg="#21352a" if dark else "#eaf1e4",
            art_file="companion-rusty.png",
        ),
        WorldPalette(
            key="cat_loft",
            title="Sunlit Cat Loft",
            companion="Mochi",
            species="Cat",
            binomial="Felis catus",
            stages="Stages 11–20",
            subtitle="Sunbeams, frost &amp; lightning rows",
            accent="#efa052" if dark else "#b5611a",
            bg_top="#281d22" if dark else "#fcf2e0",
            bg_bot="#171116" if dark else "#f0dfd0",
            ink="#f6efe6" if dark else "#261f1a",
            subtle="#c7b5ad" if dark else "#5e4c3f",
            pill_bg="#36272d" if dark else "#f5eadc",
            art_file="companion-mochi.png",
        ),
        WorldPalette(
            key="songbird",
            title="Songbird Canopy",
            companion="Pip",
            species="Songbird",
            binomial="Passeriformes",
            stages="Stages 21–30",
            subtitle="Blossom boughs &amp; chameleon vaults",
            accent="#68b6eb" if dark else "#246da1",
            bg_top="#131c30" if dark else "#f4f5eb",
            bg_bot="#0a101f" if dark else "#dcebf7",
            ink="#eff4fa" if dark else "#1b2530",
            subtle="#a8bdd4" if dark else "#43596d",
            pill_bg="#1d2a45" if dark else "#e4eff7",
            art_file="companion-pip.png",
        ),
    ]


BUBBLE_COLORS = {
    "red": ("#ff7a85", "#e62945", "#850d24"),
    "blue": ("#73c7ff", "#1f7af2", "#0d338f"),
    "green": ("#7af2ad", "#1ab866", "#0a5c30"),
    "yellow": ("#ffed7a", "#f5b814", "#996105"),
    "purple": ("#d199ff", "#8f3de6", "#4a178a"),
    "orange": ("#ffb86b", "#f56e1f", "#943308"),
}


def encode_png_data_uri(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def draw_leaf_path(ox: float, oy: float, angle: float, length: float, width: float) -> str:
    tx = ox + math.cos(angle) * length
    ty = oy + math.sin(angle) * length
    px = -math.sin(angle) * width
    py = math.cos(angle) * width
    mx = (ox + tx) * 0.5
    my = (oy + ty) * 0.5
    return (
        f"M {ox:.1f},{oy:.1f} "
        f"Q {mx + px:.1f},{my + py:.1f} {tx:.1f},{ty:.1f} "
        f"Q {mx - px:.1f},{my - py:.1f} {ox:.1f},{oy:.1f} Z"
    )


def draw_blossom(cx: float, cy: float, r: float, color: str, opacity: float) -> str:
    parts = []
    for i in range(5):
        a = i * (2.0 * math.pi / 5.0) - math.pi / 2.0
        px = cx + math.cos(a) * r * 0.54
        py = cy + math.sin(a) * r * 0.54
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r * 0.46:.1f}" fill="{color}" fill-opacity="{opacity:.2f}"/>'
        )
    parts.append(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 0.23:.1f}" fill="#fad661" fill-opacity="{min(1.0, opacity + 0.2):.2f}"/>'
    )
    return "\n".join(parts)


def render_bubble(
    cx: float,
    cy: float,
    r: float,
    color_key: str,
    uid: str,
    symbol: bool = True,
    dark: bool = False,
) -> tuple[str, str]:
    """Glossy specular sphere with subtle colorblind-safe geometric symbol matching BubblePalette.swift."""
    light, core, deep = BUBBLE_COLORS[color_key]
    gid = f"{uid}_b_{color_key}"
    defs = (
        f'<radialGradient id="{gid}" cx="35%" cy="32%" r="68%">'
        f'<stop offset="0%" stop-color="{light}"/>'
        f'<stop offset="56%" stop-color="{core}"/>'
        f'<stop offset="100%" stop-color="{deep}"/>'
        f"</radialGradient>"
    )
    els = [
        f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.12:.1f}" rx="{r * 0.96:.1f}" ry="{r * 0.94:.1f}" fill="#000000" fill-opacity="{"0.30" if dark else "0.14"}"/>',
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="url(#{gid})"/>',
        f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.48:.1f}" rx="{r * 0.48:.1f}" ry="{r * 0.21:.1f}" fill="{light}" fill-opacity="0.30"/>',
        f'<ellipse cx="{cx - r * 0.24:.1f}" cy="{cy - r * 0.44:.1f}" rx="{r * 0.28:.1f}" ry="{r * 0.16:.1f}" fill="#ffffff" fill-opacity="0.56"/>',
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 0.5:.1f}" fill="none" stroke="#ffffff" stroke-opacity="0.26" stroke-width="1"/>',
    ]
    if symbol:
        sr = r * 0.36
        sw = max(1.3, r * 0.10)
        sc = "#ffffff"
        op = "0.55"
        if color_key == "red":
            els.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{sr:.1f}" fill="none" stroke="{sc}" stroke-opacity="{op}" stroke-width="{sw:.1f}"/>')
        elif color_key == "blue":
            d = f"M {cx:.1f},{cy - sr:.1f} L {cx + sr:.1f},{cy:.1f} L {cx:.1f},{cy + sr:.1f} L {cx - sr:.1f},{cy:.1f} Z"
            els.append(f'<path d="{d}" fill="none" stroke="{sc}" stroke-opacity="{op}" stroke-width="{sw:.1f}"/>')
        elif color_key == "green":
            d = f"M {cx:.1f},{cy - sr:.1f} L {cx + sr * 0.95:.1f},{cy + sr * 0.75:.1f} L {cx - sr * 0.95:.1f},{cy + sr * 0.75:.1f} Z"
            els.append(f'<path d="{d}" fill="none" stroke="{sc}" stroke-opacity="{op}" stroke-width="{sw:.1f}"/>')
        elif color_key == "yellow":
            pts = []
            for i in range(8):
                rad = sr * 1.05 if i % 2 == 0 else sr * 0.45
                ang = i * math.pi / 4.0 - math.pi / 2.0
                pts.append(f"{cx + math.cos(ang) * rad:.1f},{cy + math.sin(ang) * rad:.1f}")
            els.append(f'<polygon points="{" ".join(pts)}" fill="{sc}" fill-opacity="0.62"/>')
        elif color_key == "purple":
            pts = []
            for i in range(6):
                ang = i * math.pi / 3.0 - math.pi / 6.0
                pts.append(f"{cx + math.cos(ang) * sr:.1f},{cy + math.sin(ang) * sr:.1f}")
            els.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="{sc}" stroke-opacity="{op}" stroke-width="{sw:.1f}"/>')
        elif color_key == "orange":
            d = (
                f"M {cx - sr * 0.82:.1f},{cy:.1f} L {cx + sr * 0.82:.1f},{cy:.1f} "
                f"M {cx:.1f},{cy - sr * 0.82:.1f} L {cx:.1f},{cy + sr * 0.82:.1f}"
            )
            els.append(f'<path d="{d}" fill="none" stroke="{sc}" stroke-opacity="{op}" stroke-width="{sw * 1.15:.1f}" stroke-linecap="round"/>')

    return (defs, "\n".join(els))


def render_vector_companion(key: str, cx: float, cy: float, size: float, uid: str) -> tuple[str, str]:
    """Crisp Wingspan-style vector portrait medallion matching WingspanArtwork.swift (pure SVG, CSP safe)."""
    r = size * 0.5
    defs = [f'<clipPath id="{uid}_c"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"/></clipPath>']
    els: list[str] = []

    if key == "red_panda":
        bg = "#f8f3e4"
        ring = "#c75729"
        defs.append(
            f'<radialGradient id="{uid}_h" cx="50%" cy="35%" r="65%">'
            f'<stop offset="0%" stop-color="#ed7d3d"/><stop offset="100%" stop-color="#c44b20"/>'
            f"</radialGradient>"
        )
        inner = [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{bg}"/>',
            # Soft bamboo leaf accents behind Rusty
            f'<path d="{draw_leaf_path(cx - r * 0.65, cy + r * 0.1, -0.9, r * 0.55, r * 0.13)}" fill="#5c9967" fill-opacity="0.28"/>',
            f'<path d="{draw_leaf_path(cx + r * 0.62, cy - r * 0.15, -2.1, r * 0.52, r * 0.12)}" fill="#5c9967" fill-opacity="0.28"/>',
            # Fluffy ringed tail
            f'<rect x="{cx - r * 0.90:.1f}" y="{cy + r * 0.16:.1f}" width="{r * 0.82:.1f}" height="{r * 0.36:.1f}" rx="{r * 0.18:.1f}" fill="#c44b20"/>',
            f'<rect x="{cx - r * 0.74:.1f}" y="{cy + r * 0.17:.1f}" width="{r * 0.10:.1f}" height="{r * 0.34:.1f}" rx="2" fill="#381f17" fill-opacity="0.7"/>',
            f'<rect x="{cx - r * 0.54:.1f}" y="{cy + r * 0.17:.1f}" width="{r * 0.10:.1f}" height="{r * 0.34:.1f}" rx="2" fill="#381f17" fill-opacity="0.7"/>',
            # Body
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.40:.1f}" rx="{r * 0.52:.1f}" ry="{r * 0.40:.1f}" fill="#381f17"/>',
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.36:.1f}" rx="{r * 0.36:.1f}" ry="{r * 0.25:.1f}" fill="#c44b20"/>',
            # White-tipped ears
            f'<circle cx="{cx - r * 0.38:.1f}" cy="{cy - r * 0.42:.1f}" r="{r * 0.20:.1f}" fill="#faf0dc"/>',
            f'<circle cx="{cx - r * 0.38:.1f}" cy="{cy - r * 0.40:.1f}" r="{r * 0.12:.1f}" fill="#c44b20"/>',
            f'<circle cx="{cx + r * 0.38:.1f}" cy="{cy - r * 0.42:.1f}" r="{r * 0.20:.1f}" fill="#faf0dc"/>',
            f'<circle cx="{cx + r * 0.38:.1f}" cy="{cy - r * 0.40:.1f}" r="{r * 0.12:.1f}" fill="#c44b20"/>',
            # Head
            f'<ellipse cx="{cx:.1f}" cy="{cy - r * 0.10:.1f}" rx="{r * 0.52:.1f}" ry="{r * 0.45:.1f}" fill="url(#{uid}_h)"/>',
            # Cream cheeks, brows, muzzle
            f'<ellipse cx="{cx - r * 0.28:.1f}" cy="{cy + r * 0.05:.1f}" rx="{r * 0.18:.1f}" ry="{r * 0.13:.1f}" fill="#faf0dc"/>',
            f'<ellipse cx="{cx + r * 0.28:.1f}" cy="{cy + r * 0.05:.1f}" rx="{r * 0.18:.1f}" ry="{r * 0.13:.1f}" fill="#faf0dc"/>',
            f'<ellipse cx="{cx - r * 0.18:.1f}" cy="{cy - r * 0.24:.1f}" rx="{r * 0.09:.1f}" ry="{r * 0.055:.1f}" fill="#faf0dc"/>',
            f'<ellipse cx="{cx + r * 0.18:.1f}" cy="{cy - r * 0.24:.1f}" rx="{r * 0.09:.1f}" ry="{r * 0.055:.1f}" fill="#faf0dc"/>',
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.06:.1f}" rx="{r * 0.19:.1f}" ry="{r * 0.14:.1f}" fill="#faf0dc"/>',
            # Nose & eyes
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.03:.1f}" rx="{r * 0.07:.1f}" ry="{r * 0.048:.1f}" fill="#381f17"/>',
            f'<circle cx="{cx - r * 0.20:.1f}" cy="{cy - r * 0.10:.1f}" r="{r * 0.07:.1f}" fill="#2b1710"/>',
            f'<circle cx="{cx - r * 0.22:.1f}" cy="{cy - r * 0.12:.1f}" r="{r * 0.025:.1f}" fill="#ffffff"/>',
            f'<circle cx="{cx + r * 0.20:.1f}" cy="{cy - r * 0.10:.1f}" r="{r * 0.07:.1f}" fill="#2b1710"/>',
            f'<circle cx="{cx + r * 0.18:.1f}" cy="{cy - r * 0.12:.1f}" r="{r * 0.025:.1f}" fill="#ffffff"/>',
        ]
    elif key == "cat_loft":
        bg = "#fcf4e4"
        ring = "#d17a2c"
        defs.append(
            f'<radialGradient id="{uid}_h" cx="50%" cy="35%" r="65%">'
            f'<stop offset="0%" stop-color="#e89444"/><stop offset="100%" stop-color="#be6428"/>'
            f"</radialGradient>"
        )
        inner = [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{bg}"/>',
            # Warm sunbeam diagonal
            f'<polygon points="{cx - r * 0.3:.1f},{cy - r:.1f} {cx + r * 0.35:.1f},{cy - r:.1f} {cx - r * 0.2:.1f},{cy + r:.1f} {cx - r * 0.85:.1f},{cy + r:.1f}" fill="#f7c86a" fill-opacity="0.22"/>',
            # Curled tail
            f'<path d="M {cx - r * 0.28:.1f},{cy + r * 0.44:.1f} C {cx - r * 0.78:.1f},{cy + r * 0.42:.1f} {cx - r * 0.82:.1f},{cy - r * 0.04:.1f} {cx - r * 0.56:.1f},{cy - r * 0.20:.1f}" fill="none" stroke="#e0883c" stroke-width="{r * 0.18:.1f}" stroke-linecap="round"/>',
            # Body + cream bib
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.42:.1f}" rx="{r * 0.46:.1f}" ry="{r * 0.38:.1f}" fill="#e0883c"/>',
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.42:.1f}" rx="{r * 0.25:.1f}" ry="{r * 0.28:.1f}" fill="#fcf3e1"/>',
            # Pointed ears
            f'<polygon points="{cx - r * 0.12:.1f},{cy - r * 0.40:.1f} {cx - r * 0.46:.1f},{cy - r * 0.68:.1f} {cx - r * 0.46:.1f},{cy - r * 0.16:.1f}" fill="#e0883c"/>',
            f'<polygon points="{cx - r * 0.20:.1f},{cy - r * 0.38:.1f} {cx - r * 0.40:.1f},{cy - r * 0.56:.1f} {cx - r * 0.40:.1f},{cy - r * 0.24:.1f}" fill="#f7b9bd"/>',
            f'<polygon points="{cx + r * 0.12:.1f},{cy - r * 0.40:.1f} {cx + r * 0.46:.1f},{cy - r * 0.68:.1f} {cx + r * 0.46:.1f},{cy - r * 0.16:.1f}" fill="#e0883c"/>',
            f'<polygon points="{cx + r * 0.20:.1f},{cy - r * 0.38:.1f} {cx + r * 0.40:.1f},{cy - r * 0.56:.1f} {cx + r * 0.40:.1f},{cy - r * 0.24:.1f}" fill="#f7b9bd"/>',
            # Head + cream chin
            f'<ellipse cx="{cx:.1f}" cy="{cy - r * 0.08:.1f}" rx="{r * 0.50:.1f}" ry="{r * 0.42:.1f}" fill="url(#{uid}_h)"/>',
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.08:.1f}" rx="{r * 0.28:.1f}" ry="{r * 0.18:.1f}" fill="#fcf3e1"/>',
            # Tabby forehead stripes
            f'<line x1="{cx - r * 0.11:.1f}" y1="{cy - r * 0.46:.1f}" x2="{cx - r * 0.11:.1f}" y2="{cy - r * 0.28:.1f}" stroke="#994b1e" stroke-width="{r * 0.045:.1f}" stroke-linecap="round"/>',
            f'<line x1="{cx:.1f}" y1="{cy - r * 0.48:.1f}" x2="{cx:.1f}" y2="{cy - r * 0.26:.1f}" stroke="#994b1e" stroke-width="{r * 0.045:.1f}" stroke-linecap="round"/>',
            f'<line x1="{cx + r * 0.11:.1f}" y1="{cy - r * 0.46:.1f}" x2="{cx + r * 0.11:.1f}" y2="{cy - r * 0.28:.1f}" stroke="#994b1e" stroke-width="{r * 0.045:.1f}" stroke-linecap="round"/>',
            # Emerald eyes
            f'<circle cx="{cx - r * 0.20:.1f}" cy="{cy - r * 0.08:.1f}" r="{r * 0.095:.1f}" fill="#38ad75"/>',
            f'<circle cx="{cx - r * 0.20:.1f}" cy="{cy - r * 0.08:.1f}" r="{r * 0.052:.1f}" fill="#2b1e1b"/>',
            f'<circle cx="{cx - r * 0.23:.1f}" cy="{cy - r * 0.11:.1f}" r="{r * 0.025:.1f}" fill="#ffffff"/>',
            f'<circle cx="{cx + r * 0.20:.1f}" cy="{cy - r * 0.08:.1f}" r="{r * 0.095:.1f}" fill="#38ad75"/>',
            f'<circle cx="{cx + r * 0.20:.1f}" cy="{cy - r * 0.08:.1f}" r="{r * 0.052:.1f}" fill="#2b1e1b"/>',
            f'<circle cx="{cx + r * 0.17:.1f}" cy="{cy - r * 0.11:.1f}" r="{r * 0.025:.1f}" fill="#ffffff"/>',
            # Pink nose + whiskers
            f'<ellipse cx="{cx:.1f}" cy="{cy + r * 0.04:.1f}" rx="{r * 0.055:.1f}" ry="{r * 0.036:.1f}" fill="#f28f9e"/>',
            f'<line x1="{cx - r * 0.22:.1f}" y1="{cy + r * 0.07:.1f}" x2="{cx - r * 0.56:.1f}" y2="{cy + r * 0.04:.1f}" stroke="#4a3832" stroke-opacity="0.45" stroke-width="1"/>',
            f'<line x1="{cx - r * 0.22:.1f}" y1="{cy + r * 0.12:.1f}" x2="{cx - r * 0.55:.1f}" y2="{cy + r * 0.16:.1f}" stroke="#4a3832" stroke-opacity="0.45" stroke-width="1"/>',
            f'<line x1="{cx + r * 0.22:.1f}" y1="{cy + r * 0.07:.1f}" x2="{cx + r * 0.56:.1f}" y2="{cy + r * 0.04:.1f}" stroke="#4a3832" stroke-opacity="0.45" stroke-width="1"/>',
            f'<line x1="{cx + r * 0.22:.1f}" y1="{cy + r * 0.12:.1f}" x2="{cx + r * 0.55:.1f}" y2="{cy + r * 0.16:.1f}" stroke="#4a3832" stroke-opacity="0.45" stroke-width="1"/>',
        ]
    else:
        bg = "#f4f6ee"
        ring = "#338ac7"
        defs.append(
            f'<radialGradient id="{uid}_h" cx="45%" cy="30%" r="70%">'
            f'<stop offset="0%" stop-color="#3396cc"/><stop offset="100%" stop-color="#19558a"/>'
            f"</radialGradient>"
        )
        inner = [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{bg}"/>',
            # Blossom twig perch
            f'<path d="M {cx - r * 0.85:.1f},{cy + r * 0.44:.1f} Q {cx:.1f},{cy + r * 0.34:.1f} {cx + r * 0.82:.1f},{cy + r * 0.54:.1f}" fill="none" stroke="#785c52" stroke-width="{r * 0.06:.1f}" stroke-linecap="round"/>',
            draw_blossom(cx - r * 0.52, cy + r * 0.40, r * 0.18, "#faadc2", 0.78),
            # Tail feathers
            f'<polygon points="{cx - r * 0.20:.1f},{cy + r * 0.14:.1f} {cx - r * 0.72:.1f},{cy + r * 0.36:.1f} {cx - r * 0.60:.1f},{cy + r * 0.50:.1f} {cx - r * 0.08:.1f},{cy + r * 0.30:.1f}" fill="#185185"/>',
            # Plump borb body
            f'<ellipse cx="{cx + r * 0.04:.1f}" cy="{cy + r * 0.02:.1f}" rx="{r * 0.48:.1f}" ry="{r * 0.44:.1f}" fill="url(#{uid}_h)"/>',
            # Warm coral breast + cream belly
            f'<ellipse cx="{cx + r * 0.16:.1f}" cy="{cy + r * 0.12:.1f}" rx="{r * 0.31:.1f}" ry="{r * 0.27:.1f}" fill="#f27d52"/>',
            f'<ellipse cx="{cx + r * 0.14:.1f}" cy="{cy + r * 0.28:.1f}" rx="{r * 0.20:.1f}" ry="{r * 0.13:.1f}" fill="#faf1dc" fill-opacity="0.88"/>',
            # Folded turquoise wing
            f'<path d="M {cx - r * 0.28:.1f},{cy - r * 0.02:.1f} Q {cx - r * 0.08:.1f},{cy + r * 0.34:.1f} {cx + r * 0.20:.1f},{cy + r * 0.18:.1f} Q {cx + r * 0.02:.1f},{cy - r * 0.12:.1f} {cx - r * 0.28:.1f},{cy - r * 0.02:.1f} Z" fill="#298bc2" stroke="#ffffff" stroke-opacity="0.35" stroke-width="1"/>',
            # Crown crest
            f'<path d="M {cx - r * 0.02:.1f},{cy - r * 0.38:.1f} Q {cx - r * 0.04:.1f},{cy - r * 0.56:.1f} {cx - r * 0.22:.1f},{cy - r * 0.58:.1f}" fill="none" stroke="#298bc2" stroke-width="{r * 0.07:.1f}" stroke-linecap="round"/>',
            # Amber beak
            f'<polygon points="{cx + r * 0.42:.1f},{cy - r * 0.18:.1f} {cx + r * 0.68:.1f},{cy - r * 0.10:.1f} {cx + r * 0.42:.1f},{cy - r * 0.02:.1f}" fill="#f0b23c"/>',
            # Bright eye
            f'<circle cx="{cx + r * 0.22:.1f}" cy="{cy - r * 0.16:.1f}" r="{r * 0.11:.1f}" fill="#faf1dc" fill-opacity="0.85"/>',
            f'<circle cx="{cx + r * 0.22:.1f}" cy="{cy - r * 0.16:.1f}" r="{r * 0.08:.1f}" fill="#1f2128"/>',
            f'<circle cx="{cx + r * 0.20:.1f}" cy="{cy - r * 0.18:.1f}" r="{r * 0.03:.1f}" fill="#ffffff"/>',
        ]

    els.append(f'<g clip-path="url(#{uid}_c)">\n' + "\n".join(inner) + "\n</g>")
    els.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 1.5:.1f}" fill="none" stroke="{ring}" stroke-opacity="0.72" stroke-width="2.5"/>')
    return ("\n".join(defs), "\n".join(els))


def render_world_backdrop(world: WorldPalette, w: float, h: float, uid: str, dark: bool) -> tuple[str, str]:
    defs = [
        f'<linearGradient id="{uid}_bg" x1="12%" y1="0%" x2="88%" y2="100%">'
        f'<stop offset="0%" stop-color="{world.bg_top}"/>'
        f'<stop offset="100%" stop-color="{world.bg_bot}"/>'
        f"</linearGradient>"
    ]
    els = [f'<rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}_bg)"/>']

    if world.key == "red_panda":
        stalk_col = "#59a372" if dark else "#4c8a5c"
        for xf, sw, op in [(0.06, 6.0, 0.22), (0.12, 3.6, 0.14), (0.88, 3.6, 0.14), (0.94, 6.0, 0.22)]:
            bx = w * xf
            els.append(
                f'<path d="M {bx:.1f},{h:.1f} Q {bx + (4 if xf < 0.5 else -4):.1f},{h * 0.5:.1f} {bx + (7 if xf < 0.5 else -7):.1f},0" '
                f'fill="none" stroke="{stalk_col}" stroke-opacity="{op:.2f}" stroke-width="{sw:.1f}"/>'
            )
            for seg in (0.28, 0.54, 0.78):
                ny = h * seg
                els.append(
                    f'<line x1="{bx - sw:.1f}" y1="{ny:.1f}" x2="{bx + sw:.1f}" y2="{ny:.1f}" '
                    f'stroke="{stalk_col}" stroke-opacity="{op * 1.4:.2f}" stroke-width="1.5"/>'
                )
                ang = -0.45 if xf < 0.5 else (math.pi + 0.45)
                els.append(
                    f'<path d="{draw_leaf_path(bx, ny, ang, 24, 7)}" fill="{stalk_col}" fill-opacity="{op * 1.15:.2f}"/>'
                )
        for px, py, ang in [(0.24, 0.22, 0.5), (0.76, 0.28, 2.2), (0.68, 0.76, 1.1)]:
            els.append(
                f'<path d="{draw_leaf_path(w * px, h * py, ang, 10, 4.5)}" fill="#f08594" fill-opacity="{"0.24" if dark else "0.32"}"/>'
            )

    elif world.key == "cat_loft":
        beam_op = "0.08" if dark else "0.22"
        for xf in (0.22, 0.54, 0.84):
            x0 = w * xf
            els.append(
                f'<polygon points="{x0 - 20:.1f},0 {x0 + 24:.1f},0 {x0 - 52:.1f},{h:.1f} {x0 - 96:.1f},{h:.1f}" '
                f'fill="#ffd685" fill-opacity="{beam_op}"/>'
            )
        ivy_col = "#64ad75" if dark else "#4e8a55"
        for side in (-1, 1):
            sx = 14 if side < 0 else w - 14
            for step in range(1, 5):
                vy = h * (step / 5.4)
                vx = sx - side * (math.sin(step * 1.1) * 7 + 4)
                ang = 0.55 if side < 0 else (math.pi - 0.55)
                els.append(
                    f'<path d="{draw_leaf_path(vx, vy, ang, 16, 7.5)}" fill="{ivy_col}" fill-opacity="{"0.22" if dark else "0.26"}"/>'
                )

    else:
        bough_col = "#877180" if dark else "#755a52"
        for side, yf in [(-1, 0.64), (1, 0.34)]:
            ax = 0 if side < 0 else w
            tx = w * 0.26 if side < 0 else w * 0.74
            by = h * yf
            ty = by - 22
            els.append(
                f'<path d="M {ax:.1f},{by:.1f} Q {(ax + tx) * 0.5:.1f},{by - 8:.1f} {tx:.1f},{ty:.1f}" '
                f'fill="none" stroke="{bough_col}" stroke-opacity="0.34" stroke-width="2.4" stroke-linecap="round"/>'
            )
            for k in (0.35, 0.65, 0.92):
                bx = ax + (tx - ax) * k
                bby = by + (ty - by) * k
                els.append(draw_blossom(bx, bby, 7.5, "#faadc2", 0.42 if dark else 0.56))
        if dark:
            for sx, sy, sr in [(0.18, 0.20, 1.4), (0.36, 0.14, 1.1), (0.68, 0.18, 1.6), (0.82, 0.72, 1.3), (0.24, 0.78, 1.2)]:
                els.append(f'<circle cx="{w * sx:.1f}" cy="{h * sy:.1f}" r="{sr:.1f}" fill="#ffffff" fill-opacity="0.32"/>')

    return ("\n".join(defs), "\n".join(els))


def render_hex_cluster_sculpture(
    cx: float,
    cy: float,
    r: float,
    scheme: str,
    uid: str,
) -> tuple[str, str]:
    """Architectural hex-packed glossy bubble cluster + dotted 1-bounce aim arc."""
    dark = scheme == "dark"
    defs: list[str] = []
    els: list[str] = []

    # Soft botanical aura behind the cluster
    aura_col = "#68b6eb" if dark else "#c75729"
    defs.append(
        f'<radialGradient id="{uid}_aura" cx="50%" cy="50%" r="50%">'
        f'<stop offset="0%" stop-color="{aura_col}" stop-opacity="{"0.16" if dark else "0.10"}"/>'
        f'<stop offset="65%" stop-color="{aura_col}" stop-opacity="{"0.05" if dark else "0.03"}"/>'
        f'<stop offset="100%" stop-color="{aura_col}" stop-opacity="0"/>'
        f"</radialGradient>"
    )
    els.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 6.8:.1f}" fill="url(#{uid}_aura)"/>')

    # Subtle dotted 1-bounce bank-shot trajectory into the cluster
    aim_col = "#efa052" if dark else "#c75729"
    p0 = (cx - r * 3.6, cy + r * 4.3)
    p1 = (cx + r * 4.4, cy + r * 1.5)
    p2 = (cx + r * 1.9, cy + r * 0.25)
    for seg_a, seg_b, steps in [(p0, p1, 9), (p1, p2, 4)]:
        for i in range(steps):
            t = i / float(steps)
            dx = seg_a[0] + (seg_b[0] - seg_a[0]) * t
            dy = seg_a[1] + (seg_b[1] - seg_a[1]) * t
            op = 0.28 + 0.56 * (1.0 - t * 0.45)
            els.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{r * 0.14:.1f}" fill="{aim_col}" fill-opacity="{op:.2f}"/>')
    # Crisp bounce node ring
    els.append(f'<circle cx="{p1[0]:.1f}" cy="{p1[1]:.1f}" r="{r * 0.30:.1f}" fill="none" stroke="{aim_col}" stroke-width="2" stroke-opacity="0.78"/>')

    # Hex-packed cluster (exact sqrt(3)*r row spacing)
    dy_step = math.sqrt(3.0) * r
    layout = [
        # (row, col_offset, color)
        (-2, -1.5, "red"),
        (-2, -0.5, "red"),
        (-2, 0.5, "blue"),
        (-2, 1.5, "green"),
        (-2, 2.5, "yellow"),
        (-1, -1.0, "orange"),
        (-1, 0.0, "blue"),
        (-1, 1.0, "purple"),
        (-1, 2.0, "green"),
        (0, -0.5, "yellow"),
        (0, 0.5, "purple"),
        (0, 1.5, "red"),
        (1, 0.0, "orange"),
        (1, 1.0, "blue"),
    ]
    seen_colors: set[str] = set()
    for row, col_off, col_key in layout:
        bx = cx + col_off * (2.0 * r)
        by = cy + row * dy_step - r * 0.6
        b_def, b_el = render_bubble(bx, by, r * 0.96, col_key, uid, symbol=True, dark=dark)
        if col_key not in seen_colors:
            defs.append(b_def)
            seen_colors.add(col_key)
        els.append(b_el)

    return ("\n".join(defs), "\n".join(els))


def build_org_banner(scheme: str) -> str:
    w, h = 1280, 360
    surf = SURFACES[scheme]
    worlds = get_worlds(scheme)
    dark = scheme == "dark"

    cl_defs, cl_els = render_hex_cluster_sculpture(1018, 178, 25, scheme, f"org_{scheme}")

    # Three crisp vector companion medallions (Mochi centered on top like HomeView)
    med_defs: list[str] = []
    med_els: list[str] = []
    med_specs = [
        (worlds[0].key, 692, 162, 74),
        (worlds[2].key, 844, 162, 74),
        (worlds[1].key, 768, 144, 86),
    ]
    for mkey, mx, my, msize in med_specs:
        md, me = render_vector_companion(mkey, mx, my, msize, f"omed_{scheme}_{mkey}")
        med_defs.append(md)
        med_els.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="{msize * 0.5 + 4:.1f}" fill="{surf.canvas_a}"/>')
        med_els.append(me)

    # Bottom-left 3-sanctuary legend
    legend_els: list[str] = []
    lx = 68.0
    for world in worlds:
        legend_els.append(f'<circle cx="{lx + 4.5:.1f}" cy="306" r="4.5" fill="{world.accent}"/>')
        legend_els.append(
            f'<text x="{lx + 16:.1f}" y="310.5" font-family="{SANS}" font-size="13.5" '
            f'font-weight="500" fill="{surf.muted}">{world.title}</text>'
        )
        lx += 34 + len(world.title) * 7.6 + 18

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Whiskers &amp; Wings — A naturalist bubble shooter across Red Panda Grove, Sunlit Cat Loft, and Songbird Canopy.">
  <defs>
    <clipPath id="clip_{scheme}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="22"/>
    </clipPath>
    <linearGradient id="bg_{scheme}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{surf.canvas_a}"/>
      <stop offset="100%" stop-color="{surf.canvas_b}"/>
    </linearGradient>
    {cl_defs}
    {"".join(med_defs)}
  </defs>

  <g clip-path="url(#clip_{scheme})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#bg_{scheme})"/>
    <!-- Delicate archival botanical corner leaves -->
    <path d="{draw_leaf_path(24, 34, 0.55, 44, 11)}" fill="{worlds[0].accent}" fill-opacity="{"0.16" if dark else "0.11"}"/>
    <path d="{draw_leaf_path(18, 62, 0.18, 34, 9)}" fill="#4c8a5c" fill-opacity="{"0.20" if dark else "0.14"}"/>
    {cl_els}
    {"".join(med_els)}

    <!-- Editorial Brand Lockup -->
    <text x="68" y="128" font-family="{SERIF}" font-size="60" font-weight="600" letter-spacing="-1.4" fill="{surf.ink}">Whiskers &amp; Wings</text>
    <text x="70" y="176" font-family="{SERIF}" font-size="22" font-weight="400" letter-spacing="-0.2" fill="{surf.ink}" fill-opacity="0.88">A cozy naturalist bubble shooter for iPhone, iPad, and Mac.</text>
    <text x="70" y="214" font-family="{SANS}" font-size="15.5" font-weight="400" fill="{surf.muted}">30 handcrafted stages · 30 Field Guide animal facts · Offline, private, and accessible.</text>
    <text x="70" y="242" font-family="{SANS}" font-size="14" font-weight="500" fill="{surf.muted}" fill-opacity="0.86">Companions: Rusty the Red Panda · Mochi the Cat · Pip the Songbird</text>

    <line x1="68" y1="278" x2="612" y2="278" stroke="{surf.divider}" stroke-width="1"/>
    {"".join(legend_els)}
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="22" fill="none" stroke="{surf.border}" stroke-width="1"/>
</svg>
'''


def build_sanctuaries_strip(scheme: str) -> str:
    w, h = 1280, 260
    surf = SURFACES[scheme]
    worlds = get_worlds(scheme)
    dark = scheme == "dark"

    gap = 18
    card_w = (w - gap * 2) / 3.0  # 414.66 -> use exact 414 with 19px gaps (414*3 + 38 = 1280 exact!)
    card_w = 414
    gap = 19
    art_h = 192
    foot_h = h - art_h

    all_defs: list[str] = []
    all_cards: list[str] = []

    for idx, world in enumerate(worlds):
        x = idx * (card_w + gap)
        uid = f"st_{scheme}_{world.key}"
        bd_defs, bd_els = render_world_backdrop(world, card_w, art_h, uid, dark)
        comp_defs, comp_els = render_vector_companion(world.key, 82, 98, 92, f"{uid}_comp")
        all_defs.extend([bd_defs, comp_defs])
        all_defs.append(
            f'<clipPath id="{uid}_card"><rect x="0.5" y="0.5" width="{card_w - 1}" height="{h - 1}" rx="18"/></clipPath>'
        )
        all_defs.append(
            f'<clipPath id="{uid}_art"><rect x="0" y="0" width="{card_w}" height="{art_h}"/></clipPath>'
        )

        pill_text = f"{world.companion} · {world.stages}"
        pill_widths = {"red_panda": 158, "cat_loft": 172, "songbird": 154}
        pill_w = pill_widths[world.key]
        pill_x = 20
        pill_y = art_h + (foot_h - 30) / 2

        card_svg = f'''  <g transform="translate({x}, 0)">
    <g clip-path="url(#{uid}_card)">
      <rect x="0" y="0" width="{card_w}" height="{h}" fill="{surf.card}"/>
      <g clip-path="url(#{uid}_art)">
        {bd_els}
        {comp_els}
        <text x="148" y="84" font-family="{SERIF}" font-size="24" font-weight="600" letter-spacing="-0.4" fill="{world.ink}">{world.title}</text>
        <text x="148" y="109" font-family="{SERIF}" font-style="italic" font-size="13.5" fill="{world.accent}">{world.binomial}</text>
        <text x="148" y="135" font-family="{SANS}" font-size="13" font-weight="400" fill="{world.subtle}">{world.subtitle}</text>
      </g>
      <line x1="0" y1="{art_h}" x2="{card_w}" y2="{art_h}" stroke="{surf.divider}" stroke-width="1"/>
      <rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w}" height="30" rx="15" fill="{world.pill_bg}"/>
      <circle cx="{pill_x + 15:.1f}" cy="{pill_y + 15:.1f}" r="4.2" fill="{world.accent}"/>
      <text x="{pill_x + 26:.1f}" y="{pill_y + 19.2:.1f}" font-family="{SANS}" font-size="12.5" font-weight="500" fill="{surf.ink}" fill-opacity="0.86">{pill_text}</text>
      <text x="{card_w - 20}" y="{pill_y + 19.2:.1f}" text-anchor="end" font-family="{SANS}" font-size="12" font-weight="500" fill="{surf.muted}">10 Field Notes</text>
    </g>
    <rect x="0.5" y="0.5" width="{card_w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{surf.border}" stroke-width="1"/>
  </g>'''
        all_cards.append(card_svg)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Three animal sanctuary worlds: Red Panda Grove with Rusty, Sunlit Cat Loft with Mochi, and Songbird Canopy with Pip.">
  <defs>
    {"".join(all_defs)}
  </defs>
{chr(10).join(all_cards)}
</svg>
'''


def build_repo_banner(scheme: str) -> str:
    w, h = 1280, 280
    surf = SURFACES[scheme]
    worlds = get_worlds(scheme)
    dark = scheme == "dark"

    cl_defs, cl_els = render_hex_cluster_sculpture(1062, 146, 21, scheme, f"rep_{scheme}")
    m1_d, m1_e = render_vector_companion("red_panda", 88, 146, 56, f"rm1_{scheme}")
    m2_d, m2_e = render_vector_companion("cat_loft", 142, 134, 66, f"rm2_{scheme}")
    m3_d, m3_e = render_vector_companion("songbird", 196, 146, 56, f"rm3_{scheme}")

    # 3-sanctuary bottom accent ribbon
    seg_w = w / 3.0
    bar_els = [
        f'<rect x="{idx * seg_w:.1f}" y="{h - 5}" width="{seg_w + 0.5:.1f}" height="5" fill="{world.accent}" fill-opacity="{"0.82" if dark else "0.76"}"/>'
        for idx, world in enumerate(worlds)
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Whiskers &amp; Wings — Native SwiftUI animal-sanctuary bubble shooter for iPhone, iPad, and Mac.">
  <defs>
    <clipPath id="rclip_{scheme}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="20"/>
    </clipPath>
    <linearGradient id="rbg_{scheme}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{surf.canvas_a}"/>
      <stop offset="100%" stop-color="{surf.canvas_b}"/>
    </linearGradient>
    {cl_defs}
    {m1_d}
    {m2_d}
    {m3_d}
  </defs>

  <g clip-path="url(#rclip_{scheme})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#rbg_{scheme})"/>
    {cl_els}
    {m1_e}
    {m3_e}
    {m2_e}

    <text x="264" y="114" font-family="{SERIF}" font-size="52" font-weight="600" letter-spacing="-1.2" fill="{surf.ink}">Whiskers &amp; Wings</text>
    <text x="266" y="156" font-family="{SERIF}" font-size="21" font-weight="400" letter-spacing="-0.2" fill="{surf.ink}" fill-opacity="0.88">A Wingspan-inspired bubble shooter for iPhone, iPad, and Mac.</text>
    <text x="266" y="194" font-family="{SANS}" font-size="15" font-weight="400" fill="{surf.muted}">Red Panda Grove · Sunlit Cat Loft · Songbird Canopy · 30-Fact Field Guide · Real-Time C11 DSP</text>

    {"".join(bar_els)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="20" fill="none" stroke="{surf.border}" stroke-width="1"/>
</svg>
'''


def build_social_preview(variant: str, app_root: Path) -> str:
    """1280x640 OpenGraph / GitHub social preview card (`app` = Dark, `site` = Light) using real bundled watercolor art."""
    w, h = 1280, 640
    scheme = "dark" if variant == "app" else "light"
    surf = SURFACES[scheme]
    worlds = get_worlds(scheme)
    dark = scheme == "dark"

    icon_path = app_root / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"
    icon_uri = encode_png_data_uri(icon_path)

    cl_defs, cl_els = render_hex_cluster_sculpture(1046, 174, 24, scheme, f"sp_{variant}")

    # Three sanctuary cards along bottom with 72px safe margins: 1280 - 144 = 1136; 3*366 + 2*19 = 1136 exact!
    card_w = 366
    card_h = 178
    gap = 19
    start_x = 72
    start_y = 398

    tile_defs: list[str] = []
    tile_els: list[str] = []

    for idx, world in enumerate(worlds):
        tx = start_x + idx * (card_w + gap)
        uid = f"spt_{variant}_{world.key}"
        bd_defs, bd_els = render_world_backdrop(world, card_w, card_h, uid, dark)
        tile_defs.append(bd_defs)
        tile_defs.append(
            f'<clipPath id="{uid}_c"><rect x="0.5" y="0.5" width="{card_w - 1}" height="{card_h - 1}" rx="18"/></clipPath>'
        )
        tile_defs.append(f'<clipPath id="{uid}_av"><circle cx="68" cy="89" r="44"/></clipPath>')
        art_uri = encode_png_data_uri(app_root / "Resources" / "Art" / world.art_file)

        tile_els.append(f'''  <g transform="translate({tx}, {start_y})">
    <g clip-path="url(#{uid}_c)">
      {bd_els}
      <circle cx="68" cy="89" r="47" fill="{surf.card}" fill-opacity="0.92"/>
      <image href="{art_uri}" x="24" y="45" width="88" height="88" clip-path="url(#{uid}_av)" preserveAspectRatio="xMidYMid slice"/>
      <circle cx="68" cy="89" r="45.5" fill="none" stroke="{world.accent}" stroke-opacity="0.72" stroke-width="2.5"/>
      <text x="132" y="74" font-family="{SERIF}" font-size="22" font-weight="600" letter-spacing="-0.3" fill="{world.ink}">{world.title}</text>
      <text x="132" y="99" font-family="{SERIF}" font-style="italic" font-size="13.5" fill="{world.accent}">{world.companion} · {world.binomial}</text>
      <text x="132" y="126" font-family="{SANS}" font-size="12.5" fill="{world.subtle}">{world.stages} · 10 Field Notes</text>
    </g>
    <rect x="0.5" y="0.5" width="{card_w - 1}" height="{card_h - 1}" rx="18" fill="none" stroke="{surf.border}" stroke-opacity="0.90" stroke-width="1"/>
  </g>''')

    if variant == "app":
        headline = "Whiskers &amp; Wings"
        sub1 = "Native SwiftUI animal-sanctuary bubble shooter for iPhone, iPad, and Mac."
        sub2 = "30 stages · 30-fact Field Guide · Real-time C11 DSP · Apple Accessibility"
        url_label = "github.com/whiskers-and-wings/whiskers-and-wings"
    else:
        headline = "Whiskers &amp; Wings"
        sub1 = "A Wingspan-inspired bubble shooter across three cozy animal sanctuaries."
        sub2 = "Red Panda Grove · Sunlit Cat Loft · Songbird Canopy — 100% offline &amp; private."
        url_label = "whiskers-and-wings.github.io"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <defs>
    <linearGradient id="spbg_{variant}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{surf.canvas_a}"/>
      <stop offset="100%" stop-color="{surf.canvas_b}"/>
    </linearGradient>
    <clipPath id="spico_{variant}">
      <rect x="72" y="64" width="102" height="102" rx="24"/>
    </clipPath>
    <filter id="spsh_{variant}" x="-20%" y="-15%" width="140%" height="145%">
      <feDropShadow dx="0" dy="8" stdDeviation="12" flood-color="#000000" flood-opacity="{"0.45" if dark else "0.18"}"/>
    </filter>
    {cl_defs}
    {"".join(tile_defs)}
  </defs>

  <rect x="0" y="0" width="{w}" height="{h}" fill="url(#spbg_{variant})"/>
  {cl_els}

  <!-- App Icon -->
  <g filter="url(#spsh_{variant})">
    <image href="{icon_uri}" x="72" y="64" width="102" height="102" clip-path="url(#spico_{variant})" preserveAspectRatio="xMidYMid slice"/>
    <rect x="72.5" y="64.5" width="101" height="101" rx="23.5" fill="none" stroke="#ffffff" stroke-opacity="{"0.16" if dark else "0.35"}" stroke-width="1"/>
  </g>

  <!-- Title & Copy -->
  <text x="198" y="128" font-family="{SERIF}" font-size="56" font-weight="600" letter-spacing="-1.3" fill="{surf.ink}">{headline}</text>
  <text x="200" y="158" font-family="{SANS}" font-size="15.5" font-weight="500" fill="{worlds[0].accent}">{url_label}</text>

  <text x="72" y="242" font-family="{SERIF}" font-size="25" font-weight="400" letter-spacing="-0.3" fill="{surf.ink}" fill-opacity="0.92">{sub1}</text>
  <text x="72" y="282" font-family="{SANS}" font-size="18" font-weight="400" fill="{surf.muted}">{sub2}</text>

  <line x1="72" y1="354" x2="{w - 72}" y2="354" stroke="{surf.divider}" stroke-width="1"/>

  {"".join(tile_els)}
</svg>
'''


def render_svg_to_png(svg_path: Path, png_path: Path, width: int, height: int, scale: int = 1) -> None:
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    svg_content = svg_path.read_text(encoding="utf-8")
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{
    margin: 0;
    padding: 0;
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: transparent;
  }}
  svg {{
    display: block;
    width: {width}px;
    height: {height}px;
  }}
</style>
</head>
<body>{svg_content}</body>
</html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html)
        html_path = Path(tf.name)
    try:
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            f"file://{html_path}",
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        html_path.unlink(missing_ok=True)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    svg_outputs: list[tuple[Path, str, int, int]] = [
        (ASSETS_DIR / "org-banner-light.svg", build_org_banner("light"), 1280, 360),
        (ASSETS_DIR / "org-banner-dark.svg", build_org_banner("dark"), 1280, 360),
        (ASSETS_DIR / "sanctuaries-strip-light.svg", build_sanctuaries_strip("light"), 1280, 260),
        (ASSETS_DIR / "sanctuaries-strip-dark.svg", build_sanctuaries_strip("dark"), 1280, 260),
        (ASSETS_DIR / "repo-banner-light.svg", build_repo_banner("light"), 1280, 280),
        (ASSETS_DIR / "repo-banner-dark.svg", build_repo_banner("dark"), 1280, 280),
    ]

    for path, content, w, h in svg_outputs:
        path.write_text(content, encoding="utf-8")
        preview_png = PREVIEW_DIR / f"{path.stem}.png"
        render_svg_to_png(path, preview_png, w, h, scale=1)
        print(f"Generated {path.relative_to(ROOT)} + preview")

    if not DEFAULT_APP_ROOT.exists():
        raise SystemExit(f"Expected sibling app checkout at {DEFAULT_APP_ROOT} for bundled watercolor art.")

    # Org avatar (1024x1024 PNG derived directly from bundled AppIcon-1024.png)
    src_icon = DEFAULT_APP_ROOT / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"
    dst_avatar = BRAND_DIR / "org-avatar.png"
    shutil.copyfile(src_icon, dst_avatar)
    print(f"Generated {dst_avatar.relative_to(ROOT)} (1024x1024)")

    # Social preview cards (1280x640 PNG)
    for variant in ("app", "site"):
        svg_tmp = PREVIEW_DIR / f"social-preview-{variant}.svg"
        png_out = BRAND_DIR / f"social-preview-{variant}.png"
        svg_tmp.write_text(build_social_preview(variant, DEFAULT_APP_ROOT), encoding="utf-8")
        render_svg_to_png(svg_tmp, png_out, 1280, 640, scale=1)
        print(f"Generated {png_out.relative_to(ROOT)} (1280x640)")


if __name__ == "__main__":
    main()
