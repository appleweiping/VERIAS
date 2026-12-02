"""Render the publication-grade VERIAS architecture diagram (`fig2_verias_framework.{pdf,png}`).

Follows a strict clean black-text-on-white-background (`SLATE-Rec` / top-venue) visual language:
  * Pure `#FFFFFF` white canvas and pure `#FFFFFF` box fills throughout (zero pastel/colored box fills)
  * Outer bands: `#FFFFFF` fill with `#9CA3AF` neutral gray dashed rounded frames
  * Stage containers (`C1..C4`): `#FFFFFF` fill with `#9CA3AF` solid rounded frames and bold black headers
  * Inner sub-modules & callouts: `#FFFFFF` fill with crisp `#1E293B` solid/dashed rounded frames
  * All text in crisp black (`#111827`) / dark charcoal (`#334155`), all arrows in crisp `#111827` black
  * Small flat technical micro-icons inside white sub-cards + real HD `Bandgap-06` SPICE & `.sch` cards
  * Zero text/line/border overlaps anywhere
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "paper/figures"

# Clean Black-on-White Palette (zero heavy colored fills or colored text)
C_BLACK = "#111827"      # Primary text, primary arrows, solid inner borders
C_CHARCOAL = "#1E293B"   # Dashed inner borders & secondary bold text
C_SUBTEXT = "#374151"    # Subtitle / body text (dark slate, high contrast on white)
C_OUTER = "#9CA3AF"      # Neutral gray outer dashed/solid stage borders
C_RULE = "#D1D5DB"       # Subtle internal divider rule
# Muted icon-only stroke accents (used ONLY inside tiny 1.5-unit flat icons, like SLATE-Rec)
IC_BLUE = "#2B6CB0"
IC_GREEN = "#2F855A"
IC_AMBER = "#C05621"
IC_TEAL = "#2C7A7B"
IC_RED = "#C53030"


def render_spice_card_hd(spice_path: Path, target_w: int = 560, target_h: int = 760, highlight_perm: bool = False) -> np.ndarray:
    """Render real dataset `Bandgap-06.sp` netlist lines in crisp monochrome on pure white."""
    lines = [ln.strip() for ln in spice_path.read_text().splitlines() if ln.strip() and not ln.strip().startswith("*")]
    sel = [l for l in lines if any(l.upper().startswith(p) for p in (".SUBCKT", "Q", "R", ".ENDS"))][:11]

    im = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    f_mono_b = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    f_mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    font_hdr = ImageFont.truetype(f_mono_b, 29) if Path(f_mono_b).exists() else ImageFont.load_default()
    font_ln = ImageFont.truetype(f_mono, 24) if Path(f_mono).exists() else ImageFont.load_default()
    font_tag = ImageFont.truetype(f_mono_b, 21) if Path(f_mono_b).exists() else font_ln

    y = 14
    dr.text((16, y), "Bandgap-06.sp", fill=(17, 24, 39), font=font_hdr)
    y += 38
    dr.line([(12, y), (target_w - 12, y)], fill=(180, 186, 196), width=2)
    y += 10

    for ln in sel:
        short = ln if len(ln) <= 25 else ln[:24] + "…"
        f_use = font_tag if short.upper().startswith(".") else font_ln
        dr.text((16, y), short, fill=(24, 30, 40), font=f_use)
        y += 33
        if y + 74 > target_h:
            break

    by0 = target_h - 58
    dr.rounded_rectangle([14, by0, target_w - 14, target_h - 12], radius=10, fill=(255, 255, 255), outline=(30, 41, 59), width=2)
    tag_str = "Order: Q1..Q5 vs Q5..Q1?" if highlight_perm else "Hypergraph N=(V,E,T,H)"
    dr.text((22, by0 + 11), tag_str, fill=(17, 24, 39), font=font_tag)
    return np.array(im)


def rbox(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    *,
    fc: str = "#FFFFFF",
    ec: str = C_CHARCOAL,
    lw: float = 1.45,
    ls: str | tuple = "solid",
    r: float = 0.8,
    zorder: int = 2,
):
    p = FancyBboxPatch(
        (x0, y0),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(p)
    return p


def arrow(
    ax,
    p0: tuple[float, float],
    p1: tuple[float, float],
    *,
    col: str = C_BLACK,
    lw: float = 1.75,
    ls: str | tuple = "solid",
    ms: float = 12.0,
    rad: float = 0.0,
    zorder: int = 8,
):
    conn = f"arc3,rad={rad}" if abs(rad) > 1e-6 else "arc3,rad=0.0"
    ar = FancyArrowPatch(
        p0,
        p1,
        connectionstyle=conn,
        arrowstyle="-|>",
        mutation_scale=ms,
        linewidth=lw,
        linestyle=ls,
        edgecolor=col,
        facecolor=col,
        shrinkA=0.0,
        shrinkB=0.0,
        zorder=zorder,
    )
    ax.add_patch(ar)
    return ar


def paste_image_in_box(
    ax,
    img_arr: np.ndarray,
    x0: float,
    y0: float,
    w: float,
    h: float,
    title: str,
    badge_text: str,
    *,
    solid_dark: bool = False,
):
    """Draw white-background schematic/SPICE card with crisp monochrome header and bottom pill."""
    rbox(ax, x0, y0, w, h, fc="#FFFFFF", ec=C_BLACK if solid_dark else C_OUTER, lw=1.65, r=0.55, zorder=3)
    hdr_h = 1.72
    ax.plot([x0 + 0.16, x0 + w - 0.16], [y0 + h - hdr_h, y0 + h - hdr_h], color=C_RULE, lw=1.0, zorder=4)
    ax.text(x0 + w / 2, y0 + h - hdr_h / 2 - 0.02, title, ha="center", va="center",
            fontsize=8.2, fontweight="bold", color=C_BLACK, zorder=5)

    foot_h = 1.68 if badge_text else 0.25
    avail_x0 = x0 + 0.30
    avail_w = w - 0.60
    avail_y0 = y0 + foot_h + 0.18
    avail_h = h - hdr_h - foot_h - 0.32

    ih, iw = img_arr.shape[:2]
    img_aspect = iw / max(1.0, float(ih))
    box_aspect = avail_w / max(0.1, avail_h)
    if img_aspect > box_aspect:
        dw = avail_w
        dh = avail_w / img_aspect
    else:
        dh = avail_h
        dw = avail_h * img_aspect
    px0 = avail_x0 + (avail_w - dw) / 2
    py0 = avail_y0 + (avail_h - dh) / 2
    ax.imshow(img_arr, extent=[px0, px0 + dw, py0, py0 + dh], interpolation="lanczos", zorder=4, aspect="auto")

    if badge_text:
        rbox(ax, x0 + 0.32, y0 + 0.24, w - 0.64, foot_h - 0.34, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.1, r=0.32, zorder=5)
        ax.text(x0 + w / 2, y0 + 0.24 + (foot_h - 0.34) / 2, badge_text, ha="center", va="center",
                fontsize=6.55, fontweight="bold", color=C_BLACK, zorder=6)


# ---------------- Minimal Flat Micro-Icons Inside Pure-White Sub-Modules ---------------- #

def icon_shuffle_index(ax, cx: float, cy: float, col: str = IC_AMBER):
    ax.plot([cx - 1.10, cx - 0.35, cx + 0.35, cx + 1.00], [cy + 0.52, cy + 0.52, cy - 0.52, cy - 0.52], color=col, lw=1.9, zorder=6)
    ax.plot([cx - 1.10, cx - 0.35, cx + 0.35, cx + 1.00], [cy - 0.52, cy - 0.52, cy + 0.52, cy + 0.52], color=C_CHARCOAL, lw=1.9, zorder=6)
    arrow(ax, (cx + 0.80, cy + 0.52), (cx + 1.25, cy + 0.52), col=C_CHARCOAL, lw=1.6, ms=8.5)
    arrow(ax, (cx + 0.80, cy - 0.52), (cx + 1.25, cy - 0.52), col=col, lw=1.6, ms=8.5)


def icon_dogleg_mismatch(ax, cx: float, cy: float, col: str = IC_TEAL):
    ax.add_patch(Circle((cx - 0.72, cy + 0.65), 0.21, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.6, zorder=7))
    ax.add_patch(Circle((cx + 0.72, cy - 0.65), 0.21, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.6, zorder=7))
    ax.plot([cx - 0.72, cx - 0.72, cx + 0.72, cx + 0.72], [cy + 0.44, cy, cy, cy - 0.44], color=col, lw=1.9, zorder=6)
    ax.plot([cx - 1.20, cx + 1.20], [cy + 0.22, cy + 0.22], color=IC_RED, lw=1.4, ls=(0, (2, 1.5)), zorder=6)


def icon_wire_overlap(ax, cx: float, cy: float, col: str = IC_RED):
    rbox(ax, cx - 0.82, cy - 0.62, 1.64, 1.24, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.5, r=0.20, zorder=6)
    ax.plot([cx - 1.25, cx + 1.25], [cy - 0.40, cy + 0.40], color=col, lw=2.0, zorder=7)
    ax.plot([cx - 0.26, cx + 0.26], [cy + 0.26, cy - 0.26], color=col, lw=1.9, zorder=8)


def icon_laplacian_graph(ax, cx: float, cy: float, col: str = IC_BLUE):
    ax.plot([cx - 1.00, cx + 1.00], [cy + 0.88, cy + 0.88], color=C_CHARCOAL, lw=2.0, zorder=6)
    ax.plot([cx - 1.00, cx + 1.00], [cy - 0.88, cy - 0.88], color=C_CHARCOAL, lw=2.0, zorder=6)
    pts = [(cx - 0.62, cy + 0.18), (cx + 0.62, cy + 0.18), (cx, cy - 0.34)]
    edges = [((cx - 0.62, cy + 0.88), pts[0]), ((cx + 0.62, cy + 0.88), pts[1]),
             (pts[0], pts[1]), (pts[0], pts[2]), (pts[1], pts[2]), (pts[2], (cx, cy - 0.88))]
    for a, b in edges:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=1.35, zorder=6)
    for px, py in pts:
        ax.add_patch(Circle((px, py), 0.21, facecolor="#FFFFFF", edgecolor=col, lw=1.55, zorder=7))


def icon_wl_motif(ax, cx: float, cy: float, col: str = IC_TEAL):
    ax.plot([cx, cx], [cy - 0.90, cy + 0.90], color=C_OUTER, lw=1.1, ls=(0, (2.2, 1.8)), zorder=5)
    for sx in (-0.70, 0.70):
        rbox(ax, cx + sx - 0.34, cy - 0.50, 0.68, 1.00, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.45, r=0.16, zorder=6)
    ax.plot([cx - 0.36, cx + 0.36], [cy, cy], color=col, lw=1.7, zorder=7)
    ax.add_patch(Circle((cx, cy), 0.15, facecolor=col, edgecolor="none", zorder=8))


def icon_five_heads(ax, cx: float, cy: float, col: str = IC_GREEN):
    root = (cx - 0.85, cy)
    ys = np.linspace(cy - 0.84, cy + 0.84, 6)
    for yk in ys:
        ax.plot([root[0], cx + 0.72], [root[1], yk], color=C_CHARCOAL, lw=1.15, zorder=6)
        ax.add_patch(Circle((cx + 0.82, yk), 0.12, facecolor="#FFFFFF", edgecolor=col, lw=1.3, zorder=7))
    ax.add_patch(Circle(root, 0.23, facecolor=C_CHARCOAL, edgecolor="#FFFFFF", lw=1.1, zorder=8))


def icon_z2_mirror(ax, cx: float, cy: float, col: str = IC_BLUE):
    ax.plot([cx, cx], [cy - 0.92, cy + 0.92], color=col, lw=1.35, ls=(0, (2.5, 1.8)), zorder=6)
    p_left = Polygon([(cx - 1.04, cy - 0.58), (cx - 0.28, cy - 0.35), (cx - 0.28, cy + 0.35), (cx - 1.04, cy + 0.58)],
                     closed=True, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.45, zorder=6)
    p_right = Polygon([(cx + 1.04, cy - 0.58), (cx + 0.28, cy - 0.35), (cx + 0.28, cy + 0.35), (cx + 1.04, cy + 0.58)],
                      closed=True, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.45, zorder=6)
    ax.add_patch(p_left)
    ax.add_patch(p_right)


def icon_pin_collinear(ax, cx: float, cy: float, col: str = IC_GREEN):
    rbox(ax, cx - 0.92, cy + 0.18, 0.92, 0.64, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.35, r=0.14, zorder=6)
    rbox(ax, cx - 0.34, cy - 0.82, 0.68, 0.64, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.35, r=0.14, zorder=6)
    ax.plot([cx, cx], [cy - 0.92, cy + 0.92], color=col, lw=2.0, zorder=7)
    ax.add_patch(Circle((cx, cy + 0.18), 0.15, facecolor="#FFFFFF", edgecolor=col, lw=1.45, zorder=8))
    ax.add_patch(Circle((cx, cy - 0.18), 0.15, facecolor="#FFFFFF", edgecolor=col, lw=1.45, zorder=8))


def icon_wire_restore(ax, cx: float, cy: float, col: str = IC_TEAL):
    ax.plot([cx - 1.00, cx + 1.00], [cy, cy], color=C_CHARCOAL, lw=2.0, zorder=6)
    ax.plot([cx - 0.72, cx - 0.72], [cy, cy + 0.72], color=C_CHARCOAL, lw=1.7, zorder=6)
    ax.plot([cx, cx], [cy, cy - 0.72], color=C_CHARCOAL, lw=1.7, zorder=6)
    ax.plot([cx + 0.72, cx + 0.72], [cy, cy + 0.72], color=C_CHARCOAL, lw=1.7, zorder=6)
    for px in (cx - 0.72, cx, cx + 0.72):
        ax.add_patch(Circle((px, cy), 0.15, facecolor=col, edgecolor="none", zorder=7))


def icon_issue_audit(ax, cx: float, cy: float, col: str = IC_RED):
    ax.add_patch(Circle((cx - 0.15, cy + 0.12), 0.64, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.65, zorder=6))
    ax.plot([cx + 0.32, cx + 0.90], [cy - 0.34, cy - 0.86], color=C_CHARCOAL, lw=2.2, zorder=6)
    ax.plot([cx - 0.50, cx + 0.20], [cy + 0.12, cy + 0.12], color=col, lw=1.25, zorder=7)
    ax.plot([cx - 0.15, cx - 0.15], [cy - 0.23, cy + 0.47], color=col, lw=1.25, zorder=7)


def icon_gate_repair(ax, cx: float, cy: float, col: str = IC_GREEN):
    ax.plot([cx - 0.75, cx - 0.75], [cy - 0.62, cy + 0.62], color=C_CHARCOAL, lw=1.9, zorder=6)
    ax.plot([cx + 0.75, cx + 0.75], [cy - 0.62, cy + 0.62], color=C_CHARCOAL, lw=1.9, zorder=6)
    ax.plot([cx - 0.48, cx - 0.48], [cy - 0.42, cy + 0.42], color=C_CHARCOAL, lw=1.5, zorder=6)
    ax.plot([cx + 0.48, cx + 0.48], [cy - 0.42, cy + 0.42], color=C_CHARCOAL, lw=1.5, zorder=6)
    ax.plot([cx - 0.48, cx + 0.48], [cy, cy], color=col, lw=1.85, zorder=7)
    ax.add_patch(Circle((cx, cy), 0.15, facecolor=col, edgecolor="none", zorder=8))


def icon_steiner_tree(ax, cx: float, cy: float, col: str = IC_BLUE):
    pins = [(cx - 0.84, cy + 0.64), (cx - 0.84, cy - 0.64), (cx + 0.84, cy + 0.64), (cx + 0.84, cy - 0.64)]
    ax.plot([cx - 0.84, cx - 0.84], [cy - 0.64, cy + 0.64], color=C_CHARCOAL, lw=1.8, zorder=6)
    ax.plot([cx + 0.84, cx + 0.84], [cy - 0.64, cy + 0.64], color=C_CHARCOAL, lw=1.8, zorder=6)
    ax.plot([cx - 0.84, cx + 0.84], [cy, cy], color=col, lw=1.9, zorder=6)
    for px, py in pins:
        ax.add_patch(Circle((px, py), 0.16, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.45, zorder=7))


def icon_three_trajectories(ax, cx: float, cy: float, col: str = IC_BLUE):
    for dy in (-0.64, 0.0, 0.64):
        ax.add_patch(Circle((cx - 0.88, cy + dy), 0.16, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.45, zorder=7))
        ax.plot([cx - 0.70, cx + 0.15, cx + 0.68], [cy + dy, cy + dy * 0.35, cy], color=C_CHARCOAL, lw=1.5, zorder=6)
    ax.add_patch(Circle((cx + 0.82, cy), 0.22, facecolor=col, edgecolor="#FFFFFF", lw=1.1, zorder=8))


def icon_dual_pass_logic_gate(ax, cx: float, cy: float, col: str = IC_GREEN):
    """Flat IEEE Dual-Pass Logic Gate icon."""
    ax.plot([cx - 0.60, cx - 0.60], [cy - 0.64, cy + 0.64], color=C_CHARCOAL, lw=2.0, solid_capstyle="round", zorder=7)
    for py in (cy + 0.40, cy - 0.40):
        ax.add_patch(Circle((cx - 1.04, py), 0.17, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.5, zorder=8))
        ax.plot([cx - 0.87, cx - 0.36], [py, py], color=C_CHARCOAL, lw=1.65, zorder=6)
    ax.add_patch(Rectangle((cx - 0.36, cy - 0.64), 0.40, 1.28, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.add_patch(Wedge((cx + 0.04, cy), 0.64, -90, 90, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.plot([cx - 0.36, cx - 0.36], [cy - 0.64, cy + 0.64], color=col, lw=2.0, zorder=7)
    ax.plot([cx - 0.36, cx + 0.04], [cy + 0.64, cy + 0.64], color=col, lw=2.0, zorder=7)
    ax.plot([cx - 0.36, cx + 0.04], [cy - 0.64, cy - 0.64], color=col, lw=2.0, zorder=7)
    theta = np.linspace(-np.pi / 2, np.pi / 2, 60)
    ax.plot(cx + 0.04 + 0.64 * np.cos(theta), cy + 0.64 * np.sin(theta), color=col, lw=2.0, zorder=7)
    ax.plot([cx + 0.68, cx + 0.94], [cy, cy], color=C_CHARCOAL, lw=1.75, zorder=6)
    ax.add_patch(Circle((cx + 1.10, cy), 0.17, facecolor="#FFFFFF", edgecolor=C_CHARCOAL, lw=1.5, zorder=8))


def icon_mbr_consensus(ax, cx: float, cy: float, col: str = IC_BLUE):
    # Mini ranking table exactly in the clean visual spirit of SLATE-Rec
    rbox(ax, cx - 0.98, cy - 0.78, 1.96, 1.56, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.35, r=0.14, zorder=6)
    bars = [(0.42, 1.18, IC_BLUE), (-0.06, 0.84, IC_TEAL), (-0.52, 0.56, C_OUTER)]
    for dy, bw, bcol in bars:
        ax.add_patch(Rectangle((cx - 0.68, cy + dy - 0.11), bw, 0.22, facecolor=bcol, edgecolor="none", zorder=7))


def draw_submodule(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    icon_fn,
    accent: str,
    title: str,
    line1: str,
    line2: str,
    *,
    solid: bool = False,
):
    rbox(
        ax, x0, y0, w, h,
        fc="#FFFFFF",
        ec=C_BLACK if solid else C_CHARCOAL,
        lw=1.45 if solid else 1.25,
        ls="solid" if solid else (0, (3.6, 2.2)),
        r=0.52,
        zorder=4,
    )
    icon_cx = x0 + 1.52
    icon_cy = y0 + h / 2
    icon_fn(ax, icon_cx, icon_cy, accent)
    ax.plot([x0 + 2.95, x0 + 2.95], [y0 + 0.48, y0 + h - 0.48], color=C_RULE, lw=0.95, zorder=5)

    tx = x0 + 3.22
    ax.text(tx, y0 + h - 1.10, title, ha="left", va="center", fontsize=7.45, fontweight="bold", color=C_BLACK, zorder=6)
    ax.text(tx, y0 + h / 2 - 0.10, line1, ha="left", va="center", fontsize=6.45, color=C_CHARCOAL, zorder=6)
    ax.text(tx, y0 + 0.98, line2, ha="left", va="center", fontsize=6.25, color=C_SUBTEXT, zorder=6)


def draw_stage_column(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    stage_title: str,
    stage_sub: str,
    sub_specs: list[tuple],
):
    # Pure white stage column with clean neutral gray rounded border (matching SLATE-Rec stage containers)
    rbox(ax, x0, y0, w, h, fc="#FFFFFF", ec=C_OUTER, lw=1.75, r=0.85, zorder=3)
    hdr_h = 3.25
    ax.plot([x0 + 0.35, x0 + w - 0.35], [y0 + h - hdr_h, y0 + h - hdr_h], color=C_RULE, lw=1.0, zorder=4)

    ax.text(x0 + w / 2, y0 + h - 1.15, stage_title, ha="center", va="center",
            fontsize=8.35, fontweight="bold", color=C_BLACK, zorder=6)
    ax.text(x0 + w / 2, y0 + h - 2.45, stage_sub, ha="center", va="center",
            fontsize=6.50, color=C_SUBTEXT, zorder=6)

    sub_h = 6.38
    gap = 0.88
    top_sub_y = y0 + h - hdr_h - 0.56 - sub_h
    for idx, (icon_fn, acc, stitle, sl1, sl2, is_solid) in enumerate(sub_specs):
        sy = top_sub_y - idx * (sub_h + gap)
        draw_submodule(ax, x0 + 0.52, sy, w - 1.04, sub_h, icon_fn, acc, stitle, sl1, sl2, solid=is_solid)
        if idx < len(sub_specs) - 1:
            arrow(ax, (x0 + w / 2, sy - 0.08), (x0 + w / 2, sy - gap + 0.08), col=C_BLACK, lw=1.45, ms=9.5, zorder=7)


def _load_bg6_badge(jsonl_path: Path, default_badge: str) -> str:
    if not jsonl_path.exists():
        return default_badge
    for ln in jsonl_path.read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("pair") == "Bandgap-06":
                am = r.get("amschem") or {}
                cx = int(am.get("crossings", 0))
                bd = int(am.get("bends", 0))
                sam = am.get("S_AM")
                if sam is None:
                    sam = 0.25 * sum(float(am.get(k) or 0.0) for k in ("S_cross", "S_bend", "S_rel", "S_orient"))
                return f"S_AM={sam:.2f} | {cx}C, {bd}B"
    return default_badge


def main() -> int:
    from scripts.r9.hd_schematic_renderer import crispen_raster_schematic, render_hd_sch_png

    sp_path = ROOT / "data/r7_bench/Bandgap-06/input.sp"
    if not sp_path.exists():
        sp_path = ROOT / "runs/r9/core40/verias/Bandgap-06/input.sp"
    am_png = Path("/home/antigravity/data_external/amschem_official_preds/Bandgap-06/prediction.png")
    vr_sch = ROOT / "runs/r9/core40/verias/Bandgap-06/final/design.sch"
    if not vr_sch.exists():
        vr_sch = ROOT / "runs/r9/core40/verias_zero/Bandgap-06/final/design.sch"

    am_badge = _load_bg6_badge(ROOT / "runs/r9/core40/amschem_official.jsonl", "3C, 17B")
    vr_badge = _load_bg6_badge(ROOT / "runs/r9/core40/verias.jsonl", "100% Valid")

    sp_top_arr = render_spice_card_hd(sp_path, 560, 620, highlight_perm=True)
    sp_bot_arr = render_spice_card_hd(sp_path, 520, 860, highlight_perm=False)
    am_arr = np.array(crispen_raster_schematic(am_png, pad_px=8))
    vr_arr = np.array(render_hd_sch_png(vr_sch, zoom=3.6, crop_detached_rails=True, pad_px=10))

    fig, ax = plt.subplots(figsize=(15.2, 8.65), dpi=360)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56.6)
    ax.axis("off")

    # =========================================================================
    # TOP BAND: Diagnosed Problem
    # =========================================================================
    ax.text(
        50.0,
        55.45,
        "Diagnosed Problem: Unverified Coordinate Prediction & Detached-IR Collapse",
        ha="center",
        va="center",
        fontsize=11.4,
        fontweight="bold",
        color=C_BLACK,
    )
    rbox(ax, 1.0, 38.2, 98.0, 16.0, fc="#FFFFFF", ec=C_OUTER, lw=1.65, ls=(0, (5.5, 3.5)), r=1.15, zorder=1)

    paste_image_in_box(
        ax, sp_top_arr, 2.1, 41.3, 14.8, 12.0,
        title="SPICE Netlist",
        badge_text="Card Order Unfixed",
    )
    arrow(ax, (17.15, 48.65), (21.55, 48.65), col=C_BLACK, lw=1.85, ms=12.5)

    # Center Open-Loop Pipeline Frame (pure white fill, crisp black solid border)
    rbox(ax, 21.8, 44.65, 56.4, 8.65, fc="#FFFFFF", ec=C_BLACK, lw=1.80, r=0.75, zorder=3)
    ax.plot([22.1, 77.9], [51.45, 51.45], color=C_RULE, lw=1.0, zorder=4)
    ax.text(
        50.0, 52.35,
        "Open-Loop Direct LLM / Custom JSON-IR Pipeline (~7 Agentic Calls, 153k Tokens)",
        ha="center", va="center", fontsize=8.2, fontweight="bold", color=C_BLACK, zorder=5,
    )

    rbox(ax, 23.0, 45.35, 25.4, 5.50, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.25, ls=(0, (3.6, 2.2)), r=0.45, zorder=4)
    ax.text(35.7, 49.75, "Autoregressive Coordinate / JSON Predictor", ha="center", va="center",
            fontsize=7.35, fontweight="bold", color=C_BLACK, zorder=5)
    ax.text(35.7, 48.05, r"Tokens $\rightarrow$ Raw $(x_i, y_i)$ Slots & Wire Lists", ha="center", va="center",
            fontsize=6.65, color=C_CHARCOAL, zorder=5)
    ax.text(35.7, 46.35, "Consumes raw SPICE indices; ignores symbol pin offsets", ha="center", va="center",
            fontsize=6.20, color=C_SUBTEXT, zorder=5)

    arrow(ax, (48.60, 48.10), (51.30, 48.10), col=C_BLACK, lw=1.65, ms=11.0)

    rbox(ax, 51.5, 45.35, 25.4, 5.50, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.25, ls=(0, (3.6, 2.2)), r=0.45, zorder=4)
    ax.text(64.2, 49.75, "Detached Custom IR & Open-Loop Renderer", ha="center", va="center",
            fontsize=7.35, fontweight="bold", color=C_BLACK, zorder=5)
    ax.text(64.2, 48.05, "No Native .sch Re-Netlisting | No VF2 LVS Gate", ha="center", va="center",
            fontsize=6.65, color=C_CHARCOAL, zorder=5)
    ax.text(64.2, 46.35, "Cannot run ngspice round-trip or Virtuoso SKILL sign-off", ha="center", va="center",
            fontsize=6.20, color=C_SUBTEXT, zorder=5)

    arrow(ax, (78.45, 48.65), (82.85, 48.65), col=C_BLACK, lw=1.85, ms=12.5)

    paste_image_in_box(
        ax, am_arr, 83.1, 41.3, 14.8, 12.0,
        title="Unverified JSON IR",
        badge_text=f"{am_badge} | 0% EDA",
    )

    # Three Concrete Failure Callouts along bottom of Top Band (pure white dashed boxes + black dashed pointers)
    bot_boxes = [
        (
            18.2, 38.90, 20.2, 4.45, icon_shuffle_index, IC_AMBER,
            "Index & Order Sensitivity",
            r"Shuffling $M_1 \leftrightarrow M_k$ flips $S_{\mathrm{rel}}$",
            (28.3, 43.45), (33.5, 44.55),
        ),
        (
            39.9, 38.90, 20.2, 4.45, icon_dogleg_mismatch, IC_TEAL,
            "Slot-to-Pin Dogleg Bends",
            r"FET $(\pm 20,\mp 30)$ vs $R\,(0,\mp 30)$ jogs",
            (50.0, 43.45), (50.0, 44.55),
        ),
        (
            61.6, 38.90, 20.2, 4.45, icon_wire_overlap, IC_RED,
            "Overlap & LVS Collapse",
            r"$R_{\mathrm{ov}}=0.475$ | 15–77% Invalid",
            (71.7, 43.45), (65.5, 44.55),
        ),
    ]
    for bx, by, bw, bh, ic_fn, acc, btitle, bline, p_from, p_to in bot_boxes:
        rbox(ax, bx, by, bw, bh, fc="#FFFFFF", ec=C_CHARCOAL, lw=1.35, ls=(0, (3.8, 2.3)), r=0.52, zorder=4)
        ic_fn(ax, bx + 1.65, by + bh / 2, acc)
        ax.plot([bx + 3.12, bx + 3.12], [by + 0.45, by + bh - 0.45], color=C_RULE, lw=0.95, zorder=5)
        ax.text(bx + 3.42, by + bh - 1.30, btitle, ha="left", va="center",
                fontsize=7.30, fontweight="bold", color=C_BLACK, zorder=6)
        ax.text(bx + 3.42, by + 1.22, bline, ha="left", va="center",
                fontsize=6.40, color=C_SUBTEXT, zorder=6)
        arrow(ax, p_from, p_to, col=C_BLACK, lw=1.45, ls=(0, (3.2, 2.0)), ms=9.5)

    # =========================================================================
    # BOTTOM BAND: Proposed Framework: VERIAS
    # =========================================================================
    ax.text(
        50.0,
        36.65,
        "Proposed Framework: VERIAS (Verifier-Guided Editor-Native Realization)",
        ha="center",
        va="center",
        fontsize=11.4,
        fontweight="bold",
        color=C_BLACK,
    )
    rbox(ax, 1.0, 0.75, 98.0, 34.75, fc="#FFFFFF", ec=C_OUTER, lw=1.65, ls=(0, (5.5, 3.5)), r=1.15, zorder=1)

    # Upper Parallel Trajectory Ribbon (pure white solid box, crisp black lines, zero overlaps!)
    rbox(ax, 22.0, 31.70, 38.2, 2.85, fc="#FFFFFF", ec=C_BLACK, lw=1.45, r=0.48, zorder=4)
    ax.text(
        41.1, 33.58,
        "Optional Low-Budget Native .sch Drafts + In-Place Healing (3-Term MOS, Split-Net & Detour)",
        ha="center", va="center", fontsize=6.80, fontweight="bold", color=C_BLACK, zorder=6,
    )
    ax.text(
        41.1, 32.30,
        r"Emits Healed Native Drafts $\mathcal{F}_A$ ($\mathcal{S}_A$) + Lifted Topological Slot Relations $\mathcal{F}_B$ ($\hat{r}^x_{\mathrm{LLM}}, \hat{r}^y_{\mathrm{LLM}}$)",
        ha="center", va="center", fontsize=6.30, color=C_SUBTEXT, zorder=6,
    )
    # Clean orthogonal feed from SPICE Input + C1 hints into Draft Ribbon
    ax.plot([7.45, 7.45, 21.82], [30.45, 33.12, 33.12], color=C_BLACK, lw=1.45, zorder=5)
    arrow(ax, (21.30, 33.12), (21.92, 33.12), col=C_BLACK, lw=1.45, ms=9.5)
    arrow(ax, (23.20, 30.48), (25.20, 31.64), col=C_BLACK, lw=1.30, ls=(0, (2.6, 1.8)), ms=8.5)
    # F_B drop arrow into C2
    arrow(ax, (41.10, 31.64), (41.10, 30.48), col=C_BLACK, lw=1.50, ms=9.5)
    ax.text(41.75, 31.06, r"$\mathcal{F}_B$ Slots", ha="left", va="center",
            fontsize=6.25, fontweight="bold", color=C_BLACK, zorder=7)
    # F_A bypass line into C4 Candidate Pool (label sits cleanly ABOVE line at y=33.72, clear of outer frame y=35.50!)
    ax.plot([60.28, 76.85], [33.12, 33.12], color=C_BLACK, lw=1.50, zorder=5)
    arrow(ax, (76.85, 33.12), (76.85, 30.48), col=C_BLACK, lw=1.50, ms=10.0)
    ax.text(68.60, 33.75, r"$\mathcal{F}_A$: Healed Native .sch ($\mathcal{S}_A$)", ha="center", va="center",
            fontsize=6.40, fontweight="bold", color=C_BLACK, zorder=7)

    col_y0 = 3.70
    col_h = 26.70
    paste_image_in_box(
        ax, sp_bot_arr, 1.9, col_y0, 11.1, col_h,
        title="SPICE Input",
        badge_text="Flat / Hier .sp",
    )

    mid_y = col_y0 + col_h / 2
    arrow(ax, (13.15, mid_y), (14.65, mid_y), col=C_BLACK, lw=1.90, ms=12.0)
    ax.text(13.90, mid_y + 1.22, r"$\mathcal{F}_C$", ha="center", va="center",
            fontsize=6.7, fontweight="bold", color=C_BLACK, zorder=7)

    col_w = 16.25

    # Stage C1
    draw_stage_column(
        ax, 14.80, col_y0, col_w, col_h,
        "Equivariant Prior (C1)", "Zero-Call Spectral & WL Convention",
        [
            (
                icon_laplacian_graph, IC_BLUE,
                "Grounded Laplacians",
                r"$\mathbf{L}_{II}\mathbf{v}_I = -\mathbf{L}_{IB}\mathbf{v}_B,\; \mathbf{h}_I \in [0,1]$",
                "Sign-free VDD→GND & IN→OUT flow",
                False,
            ),
            (
                icon_wl_motif, IC_TEAL,
                "1-WL Orbits & Motifs",
                "Diff-pair, mirror, cascode, latch",
                "Semantic port-polarity tie-break",
                False,
            ),
            (
                icon_five_heads, IC_GREEN,
                "Antisymmetric 7-Head GBDT",
                r"$\hat{r}^x_{ij},\hat{r}^y_{ij},\hat{o}_i,\mathrm{axis},\hat{p}_{\mathrm{lbl}},\hat{p}(C),\hat{B}$",
                "0.000000 perm. drift (exact)",
                True,
            ),
        ],
    )

    arrow(ax, (31.18, mid_y), (32.72, mid_y), col=C_BLACK, lw=1.90, ms=12.0)

    # Stage C2
    draw_stage_column(
        ax, 32.85, col_y0, col_w, col_h,
        "Pin-Track Realizer (C2)", "Z2 CP-SAT & Envelope Bus Router",
        [
            (
                icon_z2_mirror, IC_BLUE,
                "Z2 Mirror Slot CP-SAT",
                r"$c_a\!+\!c_b\!=\!2c_{\mathrm{axis}},\; r_a\!=\!r_b$",
                "Louvain island tiling for N > 45",
                False,
            ),
            (
                icon_pin_collinear, IC_GREEN,
                "3-Term MOS & Rail Bus",
                r"Sub-slot $\delta x_i,\delta y_i$ + unified VDD/VSS",
                "Split-net heal & collinear pins",
                True,
            ),
            (
                icon_wire_restore, IC_TEAL,
                "Envelope-Bounded A*",
                "Interior VDD..GND wire restore",
                r"$\mathcal{O}(N\log N)$ corridor & detour route",
                False,
            ),
        ],
    )

    arrow(ax, (49.23, mid_y), (50.77, mid_y), col=C_BLACK, lw=1.90, ms=12.0)

    # Stage C3
    draw_stage_column(
        ax, 50.90, col_y0, col_w, col_h,
        "Surgical Refinement (C3)", "Verifier-Guided Convention & Tree Ops",
        [
            (
                icon_issue_audit, IC_RED,
                "Geometric Issue Audit",
                r"$\mathcal{E}=\mathcal{E}_{\mathrm{ov}}\cup\mathcal{E}_{\mathrm{orient}}\cup\mathcal{E}_{\mathrm{sym}}\cup\mathcal{E}_{\mathrm{rt}}$",
                "Pinpoints overlaps, doglegs & flips",
                False,
            ),
            (
                icon_gate_repair, IC_GREEN,
                "Symmetry & Polarity Ops",
                "Diode-mirror / diff / passive p→n",
                r"Planar-safe flip & $R_{\mathrm{ov}}\!=\!0$ repair",
                False,
            ),
            (
                icon_steiner_tree, IC_BLUE,
                "Port & Lexicographic Gate",
                r"Boundary I/O track align ($\mathcal{O}_{\mathrm{port}}$)",
                r"Accepts iff $\Phi_{\mathrm{conv}}(\mathcal{S}') \prec_{\mathrm{lex}} \Phi_{\mathrm{conv}}(\mathcal{S})$",
                True,
            ),
        ],
    )

    arrow(ax, (67.28, mid_y), (68.82, mid_y), col=C_BLACK, lw=1.90, ms=12.0)

    # Stage C4
    draw_stage_column(
        ax, 68.95, col_y0, 15.85, col_h,
        "Stratified MBR & Gate (C4)", "Multi-Family Native EDA Sign-Off",
        [
            (
                icon_three_trajectories, IC_BLUE,
                "Stratified Family Pool",
                r"$\{\mathcal{F}_A\text{ Draft},\; \mathcal{F}_B\text{ C2/3},\; \mathcal{F}_C\text{ Zero}\}$",
                "Leave-self-out de-cloning",
                False,
            ),
            (
                icon_dual_pass_logic_gate, IC_GREEN,
                "Dual-Pass xschem Gate",
                r"$\mathcal{I}(\widehat{\mathcal{N}},\mathcal{N})\!=\!1 \;\wedge\; R_{\mathrm{ov}}\!=\!0$",
                "Headless re-netlist + VF2 LVS",
                True,
            ),
            (
                icon_mbr_consensus, IC_BLUE,
                "Boyer-Myrvold MBR",
                r"$\max(\alpha U_{\mathrm{LSO}}\!+\!\beta L_{\mathrm{pr}}\!+\!\gamma\Phi_{\mathrm{read}}\!+\!\delta U_{\mathrm{BM}})$",
                "Frame planarity + ngspice & SKILL",
                True,
            ),
        ],
    )

    # Closed-Loop Verification Feedback Arrow cleanly below C3/C4 without touching borders
    ax.plot([76.85, 76.85, 59.0], [col_y0 - 0.10, 2.52, 2.52], color=C_BLACK, lw=1.45, ls=(0, (3.5, 2.2)), zorder=6)
    arrow(ax, (59.0, 2.52), (59.0, col_y0 - 0.10), col=C_BLACK, lw=1.45, ls=(0, (3.5, 2.2)), ms=9.5)
    ax.text(
        67.95, 1.38,
        "Closed-Loop Headless xschem LVS & Zero-Overlap Verification Feedback",
        ha="center", va="center", fontsize=6.4, fontweight="bold", color=C_BLACK, zorder=7,
    )

    arrow(ax, (84.95, mid_y), (86.65, mid_y), col=C_BLACK, lw=2.0, ms=13.0)

    paste_image_in_box(
        ax, vr_arr, 86.80, col_y0, 11.30, col_h,
        title="Certified .sch",
        badge_text=f"{vr_badge} | LVS",
        solid_dark=True,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_out = OUT_DIR / "fig2_verias_framework.png"
    pdf_out = OUT_DIR / "fig2_verias_framework.pdf"
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(pdf_out, bbox_inches="tight", pad_inches=0.04, dpi=360)
    fig.savefig(png_out, bbox_inches="tight", pad_inches=0.04, dpi=360)
    plt.close(fig)

    for venue in ("iccad2027", "icml2027", "neurips2027", "preprint"):
        vdir = ROOT / "paper" / venue / "figures"
        if vdir.parent.exists():
            vdir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(png_out, vdir / png_out.name)
            shutil.copyfile(pdf_out, vdir / pdf_out.name)
    arxiv_fig = ROOT / "paper/arxiv/figures"
    if arxiv_fig.parent.exists():
        arxiv_fig.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pdf_out, arxiv_fig / pdf_out.name)
    print(f"[fig2] Saved clean black-on-white vector {pdf_out} and HD {png_out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
