"""Render the detailed, multi-layer publication-grade VERIAS architecture diagram (`fig2_verias_framework.{pdf,png}`).

Preserves the exact visual aesthetic of the original VERIAS diagram:
  * Pure `#FFFFFF` white background
  * Two-band outer layout with rounded dark-slate dashed frames (`#2C3540`):
      - Top Band: `Diagnosed Bottlenecks: Unverified Coordinate & Detached-IR Generation`
      - Bottom Band: `Proposed Framework: VERIAS (Verifier-Guided Editor-Native Realization)`
  * Four rounded `#8C939E` stage columns (`C1..C4`) with flat IEEE/CVPR accent palette
    (`#427AA8` steel blue, `#49A25A` sage green, `#E0943A` amber, `#33968E` teal,
     `#D95B55` coral, `#7B5CC4` royal violet)
  * Flat IEEE Dual-Pass Logic Gate icon in `C4` (strictly NO shield or checkmark icon!)
  * Unobstructed connection arrows between every module + closed-loop verifier feedback arrow
  * Real high-definition `Bandgap-06` SPICE netlist and rendered schematics (`AMSchem` vs `VERIAS`)

Concretizes and deepens every stage (`C1..C4`) with internal 3-step sub-pipelines, equations,
parallel multi-trajectory flows (`T_A, T_B, T_C`), and micro-schematic diagrams.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle, Polygon, Rectangle, Wedge
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "paper/figures"

# Exact flat IEEE/CVPR palette matching original VERIAS diagram
C_DARK = "#1D242B"
C_SLATE = "#2C3540"
C_BORDER = "#8C939E"
C_HDR_BG = "#F3F6FA"
C_BLUE = "#3D77A6"
C_GREEN = "#469B57"
C_AMBER = "#DF8E33"
C_TEAL = "#2E928A"
C_RED = "#D65650"
C_VIOLET = "#7658BE"
C_TEXT = "#151A21"
C_MUTED = "#4A5462"


def render_spice_card_hd(spice_path: Path, target_w: int = 560, target_h: int = 760, highlight_perm: bool = False) -> np.ndarray:
    """Render real dataset `Bandgap-06.sp` netlist lines at crisp super-sampled resolution."""
    lines = [ln.strip() for ln in spice_path.read_text().splitlines() if ln.strip() and not ln.strip().startswith("*")]
    sel = [l for l in lines if any(l.upper().startswith(p) for p in (".SUBCKT", "Q", "R", ".ENDS"))][:11]

    im = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    f_mono_b = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    f_mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    font_hdr = ImageFont.truetype(f_mono_b, 30) if Path(f_mono_b).exists() else ImageFont.load_default()
    font_ln = ImageFont.truetype(f_mono, 25) if Path(f_mono).exists() else ImageFont.load_default()
    font_tag = ImageFont.truetype(f_mono_b, 22) if Path(f_mono_b).exists() else font_ln

    y = 14
    dr.text((16, y), "Bandgap-06.sp", fill=(23, 52, 82), font=font_hdr)
    y += 38
    dr.line([(12, y), (target_w - 12, y)], fill=(195, 204, 214), width=3)
    y += 10

    for ln in sel:
        short = ln if len(ln) <= 25 else ln[:24] + "…"
        if short.upper().startswith("."):
            col = (24, 96, 162)
        elif short.upper().startswith("Q"):
            col = (28, 118, 62)
        else:
            col = (36, 40, 46)
        dr.text((16, y), short, fill=col, font=font_ln)
        y += 33
        if y + 72 > target_h:
            break

    # Bottom technical tag inside SPICE card
    by0 = target_h - 58
    if highlight_perm:
        dr.rounded_rectangle([14, by0, target_w - 14, target_h - 12], radius=10, fill=(255, 245, 232), outline=(223, 142, 51), width=2)
        dr.text((24, by0 + 11), "Order: Q1..Q5 vs Q5..Q1?", fill=(175, 96, 16), font=font_tag)
    else:
        dr.rounded_rectangle([14, by0, target_w - 14, target_h - 12], radius=10, fill=(236, 244, 252), outline=(61, 119, 166), width=2)
        dr.text((22, by0 + 11), "Hypergraph N=(V,E,T,H)", fill=(34, 86, 132), font=font_tag)

    return np.array(im)


def rbox(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    *,
    fc: str = "#FFFFFF",
    ec: str = C_SLATE,
    lw: float = 1.5,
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
    col: str = C_DARK,
    lw: float = 1.85,
    ls: str | tuple = "solid",
    ms: float = 13.0,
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
    badge_col: str,
    badge_bg: str,
):
    """Draw framed schematic/SPICE card with crisp header bar, aspect-preserving image, and bottom metric pill."""
    rbox(ax, x0, y0, w, h, fc="#FFFFFF", ec=C_BORDER, lw=1.8, r=0.45, zorder=3)
    hdr_h = 1.75
    # Header bar
    ax.add_patch(Rectangle((x0 + 0.08, y0 + h - hdr_h), w - 0.16, hdr_h - 0.08, facecolor=C_HDR_BG, edgecolor="none", zorder=4))
    ax.plot([x0 + 0.08, x0 + w - 0.08], [y0 + h - hdr_h, y0 + h - hdr_h], color="#C5CCD6", lw=1.0, zorder=4)
    ax.text(x0 + w / 2, y0 + h - hdr_h / 2 - 0.03, title, ha="center", va="center", fontsize=8.4, fontweight="bold", color=C_TEXT, zorder=5)

    foot_h = 1.65 if badge_text else 0.25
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
        rbox(ax, x0 + 0.32, y0 + 0.24, w - 0.64, foot_h - 0.34, fc=badge_bg, ec=badge_col, lw=1.05, r=0.35, zorder=5)
        ax.text(x0 + w / 2, y0 + 0.24 + (foot_h - 0.34) / 2, badge_text, ha="center", va="center", fontsize=6.7, fontweight="bold", color=badge_col, zorder=6)


# ---------------- Micro-Icons & Technical Schematics Inside Sub-Modules ---------------- #

def icon_shuffle_index(ax, cx: float, cy: float, col: str = C_AMBER):
    ax.plot([cx - 1.15, cx - 0.35, cx + 0.35, cx + 1.05], [cy + 0.55, cy + 0.55, cy - 0.55, cy - 0.55], color=col, lw=2.0, zorder=6)
    ax.plot([cx - 1.15, cx - 0.35, cx + 0.35, cx + 1.05], [cy - 0.55, cy - 0.55, cy + 0.55, cy + 0.55], color=col, lw=2.0, zorder=6)
    arrow(ax, (cx + 0.85, cy + 0.55), (cx + 1.30, cy + 0.55), col=col, lw=1.8, ms=9)
    arrow(ax, (cx + 0.85, cy - 0.55), (cx + 1.30, cy - 0.55), col=col, lw=1.8, ms=9)


def icon_dogleg_mismatch(ax, cx: float, cy: float, col: str = C_TEAL):
    # Misaligned upper pin & lower pin forcing a 2-bend jog
    ax.add_patch(Circle((cx - 0.75, cy + 0.68), 0.22, facecolor="#FFFFFF", edgecolor=col, lw=1.7, zorder=7))
    ax.add_patch(Circle((cx + 0.75, cy - 0.68), 0.22, facecolor="#FFFFFF", edgecolor=col, lw=1.7, zorder=7))
    ax.plot([cx - 0.75, cx - 0.75, cx + 0.75, cx + 0.75], [cy + 0.46, cy, cy, cy - 0.46], color=col, lw=2.0, zorder=6)
    # Crossing horizontal trunk
    ax.plot([cx - 1.25, cx + 1.25], [cy + 0.24, cy + 0.24], color=C_RED, lw=1.5, ls=(0, (2, 1.5)), zorder=6)


def icon_wire_overlap(ax, cx: float, cy: float, col: str = C_RED):
    # Device body box crossed illegally by a wire
    rbox(ax, cx - 0.85, cy - 0.65, 1.70, 1.30, fc="#FFF3F2", ec=col, lw=1.6, r=0.22, zorder=6)
    ax.plot([cx - 1.30, cx + 1.30], [cy - 0.42, cy + 0.42], color=col, lw=2.1, zorder=7)
    ax.plot([cx - 0.28, cx + 0.28], [cy + 0.28, cy - 0.28], color="#9E1C18", lw=2.0, zorder=8)


def icon_laplacian_graph(ax, cx: float, cy: float, col: str = C_BLUE):
    # Top VDD bar, bottom GND bar, interior harmonic nodes
    ax.plot([cx - 1.05, cx + 1.05], [cy + 0.92, cy + 0.92], color=col, lw=2.1, zorder=6)
    ax.plot([cx - 1.05, cx + 1.05], [cy - 0.92, cy - 0.92], color=C_SLATE, lw=2.1, zorder=6)
    pts = [(cx - 0.65, cy + 0.18), (cx + 0.65, cy + 0.18), (cx, cy - 0.35)]
    edges = [((cx - 0.65, cy + 0.92), pts[0]), ((cx + 0.65, cy + 0.92), pts[1]), (pts[0], pts[1]), (pts[0], pts[2]), (pts[1], pts[2]), (pts[2], (cx, cy - 0.92))]
    for a, b in edges:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=1.35, zorder=6)
    for px, py in pts:
        ax.add_patch(Circle((px, py), 0.22, facecolor="#FFFFFF", edgecolor=col, lw=1.6, zorder=7))


def icon_wl_motif(ax, cx: float, cy: float, col: str = C_TEAL):
    # Symmetric orbit nodes with coupled gates
    ax.plot([cx, cx], [cy - 0.95, cy + 0.95], color=C_MUTED, lw=1.1, ls=(0, (2.2, 1.8)), zorder=5)
    for sx in (-0.72, 0.72):
        rbox(ax, cx + sx - 0.36, cy - 0.52, 0.72, 1.04, fc="#EEF9F8", ec=col, lw=1.5, r=0.18, zorder=6)
    ax.plot([cx - 0.36, cx + 0.36], [cy, cy], color=col, lw=1.7, zorder=7)
    ax.add_patch(Circle((cx, cy), 0.16, facecolor=col, edgecolor="none", zorder=8))


def icon_five_heads(ax, cx: float, cy: float, col: str = C_GREEN):
    # 1 root node fanning out to 5 prediction head terminals
    root = (cx - 0.85, cy)
    ys = np.linspace(cy - 0.82, cy + 0.82, 5)
    for yk in ys:
        ax.plot([root[0], cx + 0.72], [root[1], yk], color=col, lw=1.3, zorder=6)
        ax.add_patch(Circle((cx + 0.82, yk), 0.15, facecolor="#EDF8F0", edgecolor=col, lw=1.4, zorder=7))
    ax.add_patch(Circle(root, 0.26, facecolor=col, edgecolor="#FFFFFF", lw=1.2, zorder=8))


def icon_z2_mirror(ax, cx: float, cy: float, col: str = C_BLUE):
    # Mirror symmetry plane + reflected trapezoids
    ax.plot([cx, cx], [cy - 0.98, cy + 0.98], color=col, lw=1.4, ls=(0, (2.5, 1.8)), zorder=6)
    p_left = Polygon([(cx - 1.08, cy - 0.62), (cx - 0.30, cy - 0.38), (cx - 0.30, cy + 0.38), (cx - 1.08, cy + 0.62)], closed=True, facecolor="#EBF3FA", edgecolor=col, lw=1.5, zorder=6)
    p_right = Polygon([(cx + 1.08, cy - 0.62), (cx + 0.30, cy - 0.38), (cx + 0.30, cy + 0.38), (cx + 1.08, cy + 0.62)], closed=True, facecolor="#EBF3FA", edgecolor=col, lw=1.5, zorder=6)
    ax.add_patch(p_left)
    ax.add_patch(p_right)


def icon_pin_collinear(ax, cx: float, cy: float, col: str = C_AMBER):
    # Shifted sub-slot device aligning pin directly onto straight vertical wire
    rbox(ax, cx - 0.95, cy + 0.18, 0.95, 0.68, fc="#FFF6EC", ec=col, lw=1.4, r=0.14, zorder=6)
    rbox(ax, cx - 0.35, cy - 0.86, 0.70, 0.68, fc="#FFF6EC", ec=col, lw=1.4, r=0.14, zorder=6)
    # Straight collinear vertical pin track!
    ax.plot([cx, cx], [cy - 0.96, cy + 0.96], color=C_GREEN, lw=2.2, zorder=7)
    ax.add_patch(Circle((cx, cy + 0.18), 0.16, facecolor="#FFFFFF", edgecolor=C_GREEN, lw=1.5, zorder=8))
    ax.add_patch(Circle((cx, cy - 0.18), 0.16, facecolor="#FFFFFF", edgecolor=C_GREEN, lw=1.5, zorder=8))
    arrow(ax, (cx - 1.25, cy - 0.52), (cx - 0.45, cy - 0.52), col=col, lw=1.5, ms=8)


def icon_wire_restore(ax, cx: float, cy: float, col: str = C_TEAL):
    # Continuous orthogonal copper bus with 3 clean junctions
    ax.plot([cx - 1.05, cx + 1.05], [cy, cy], color=col, lw=2.1, zorder=6)
    ax.plot([cx - 0.75, cx - 0.75], [cy, cy + 0.75], color=col, lw=1.8, zorder=6)
    ax.plot([cx, cx], [cy, cy - 0.75], color=col, lw=1.8, zorder=6)
    ax.plot([cx + 0.75, cx + 0.75], [cy, cy + 0.75], color=col, lw=1.8, zorder=6)
    for px in (cx - 0.75, cx, cx + 0.75):
        ax.add_patch(Circle((px, cy), 0.16, facecolor=col, edgecolor="none", zorder=7))


def icon_issue_audit(ax, cx: float, cy: float, col: str = C_RED):
    # Magnifying diagnostic reticle over schematic node
    ax.add_patch(Circle((cx - 0.15, cy + 0.12), 0.68, facecolor="#FFF4F3", edgecolor=col, lw=1.7, zorder=6))
    ax.plot([cx + 0.34, cx + 0.95], [cy - 0.36, cy - 0.90], color=col, lw=2.3, zorder=6)
    ax.plot([cx - 0.55, cx + 0.25], [cy + 0.12, cy + 0.12], color=col, lw=1.2, zorder=7)
    ax.plot([cx - 0.15, cx - 0.15], [cy - 0.28, cy + 0.52], color=col, lw=1.2, zorder=7)


def icon_gate_repair(ax, cx: float, cy: float, col: str = C_AMBER):
    # Inward-facing transistor pair repair
    ax.plot([cx - 0.78, cx - 0.78], [cy - 0.65, cy + 0.65], color=col, lw=2.0, zorder=6)
    ax.plot([cx + 0.78, cx + 0.78], [cy - 0.65, cy + 0.65], color=col, lw=2.0, zorder=6)
    ax.plot([cx - 0.50, cx - 0.50], [cy - 0.45, cy + 0.45], color=col, lw=1.6, zorder=6)
    ax.plot([cx + 0.50, cx + 0.50], [cy - 0.45, cy + 0.45], color=col, lw=1.6, zorder=6)
    ax.plot([cx - 0.50, cx + 0.50], [cy, cy], color=C_GREEN, lw=1.9, zorder=7)
    ax.add_patch(Circle((cx, cy), 0.16, facecolor=C_GREEN, edgecolor="none", zorder=8))


def icon_steiner_tree(ax, cx: float, cy: float, col: str = C_TEAL):
    # Steiner minimum rectilinear tree connecting 4 pins
    pins = [(cx - 0.88, cy + 0.68), (cx - 0.88, cy - 0.68), (cx + 0.88, cy + 0.68), (cx + 0.88, cy - 0.68)]
    ax.plot([cx - 0.88, cx - 0.35, cx + 0.35, cx + 0.88], [cy + 0.68, cy, cy, cy + 0.68], color="#CBD5E1", lw=1.0, ls="dotted", zorder=5)
    ax.plot([cx - 0.88, cx - 0.88], [cy - 0.68, cy + 0.68], color=col, lw=1.9, zorder=6)
    ax.plot([cx + 0.88, cx + 0.88], [cy - 0.68, cy + 0.68], color=col, lw=1.9, zorder=6)
    ax.plot([cx - 0.88, cx + 0.88], [cy, cy], color=col, lw=2.0, zorder=6)
    for px, py in pins:
        ax.add_patch(Circle((px, py), 0.17, facecolor="#FFFFFF", edgecolor=col, lw=1.5, zorder=7))


def icon_three_trajectories(ax, cx: float, cy: float, col: str = C_VIOLET):
    # Three parallel trajectory tracks merging into arbitration node
    for dy in (-0.68, 0.0, 0.68):
        ax.add_patch(Circle((cx - 0.92, cy + dy), 0.17, facecolor="#FFFFFF", edgecolor=col, lw=1.5, zorder=7))
        ax.plot([cx - 0.74, cx + 0.15, cx + 0.72], [cy + dy, cy + dy * 0.35, cy], color=col, lw=1.6, zorder=6)
    ax.add_patch(Circle((cx + 0.85, cy), 0.24, facecolor=col, edgecolor="#FFFFFF", lw=1.2, zorder=8))


def icon_dual_pass_logic_gate(ax, cx: float, cy: float, col: str = C_GREEN):
    """Flat IEEE Dual-Pass Logic Gate icon (NO shield and NO checkmark!)."""
    # Secondary dual-pass vertical bar on left
    ax.plot([cx - 0.62, cx - 0.62], [cy - 0.68, cy + 0.68], color=col, lw=2.2, solid_capstyle="round", zorder=7)
    # Input leads from two open terminal rings
    for py in (cy + 0.42, cy - 0.42):
        ax.add_patch(Circle((cx - 1.08, py), 0.18, facecolor="#FFFFFF", edgecolor=col, lw=1.6, zorder=8))
        ax.plot([cx - 0.90, cx - 0.38], [py, py], color=col, lw=1.8, zorder=6)
    # IEEE D-gate body (rectangle left + semicircular nose right)
    ax.add_patch(Rectangle((cx - 0.38, cy - 0.68), 0.42, 1.36, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.add_patch(Wedge((cx + 0.04, cy), 0.68, -90, 90, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.plot([cx - 0.38, cx - 0.38], [cy - 0.68, cy + 0.68], color=col, lw=2.1, zorder=7)
    ax.plot([cx - 0.38, cx + 0.04], [cy + 0.68, cy + 0.68], color=col, lw=2.1, zorder=7)
    ax.plot([cx - 0.38, cx + 0.04], [cy - 0.68, cy - 0.68], color=col, lw=2.1, zorder=7)
    theta = np.linspace(-np.pi / 2, np.pi / 2, 60)
    ax.plot(cx + 0.04 + 0.68 * np.cos(theta), cy + 0.68 * np.sin(theta), color=col, lw=2.1, zorder=7)
    # Output lead + open terminal ring
    ax.plot([cx + 0.72, cx + 0.98], [cy, cy], color=col, lw=1.9, zorder=6)
    ax.add_patch(Circle((cx + 1.14, cy), 0.18, facecolor="#FFFFFF", edgecolor=col, lw=1.6, zorder=8))


def icon_mbr_consensus(ax, cx: float, cy: float, col: str = C_BLUE):
    # Consensus matrix + star winner bar
    xs = [cx - 0.75, cx - 0.25, cx + 0.25, cx + 0.75]
    hs = [0.65, 1.35, 0.95, 1.12]
    cols = ["#A6C5E2", C_GREEN, "#A6C5E2", "#A6C5E2"]
    for xk, hk, ck in zip(xs, hs, cols):
        ax.add_patch(Rectangle((xk - 0.17, cy - 0.72), 0.34, hk, facecolor=ck, edgecolor=col, lw=1.1, zorder=6))
    ax.plot([cx - 1.05, cx + 1.05], [cy - 0.72, cy - 0.72], color=C_SLATE, lw=1.4, zorder=7)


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
):
    rbox(ax, x0, y0, w, h, fc="#FFFFFF", ec=C_SLATE, lw=1.25, ls=(0, (3.2, 2.2)), r=0.52, zorder=4)
    # Subtle left accent strip inside sub-box
    icon_cx = x0 + 1.55
    icon_cy = y0 + h / 2
    icon_fn(ax, icon_cx, icon_cy, accent)
    ax.plot([x0 + 3.00, x0 + 3.00], [y0 + 0.45, y0 + h - 0.45], color="#E4E8EE", lw=1.0, zorder=5)

    tx = x0 + 3.28
    ax.text(tx, y0 + h - 1.08, title, ha="left", va="center", fontsize=7.55, fontweight="bold", color=C_TEXT, zorder=6)
    ax.text(tx, y0 + h / 2 - 0.12, line1, ha="left", va="center", fontsize=6.55, color="#252E3A", zorder=6)
    ax.text(tx, y0 + 0.98, line2, ha="left", va="center", fontsize=6.35, color=C_MUTED, zorder=6)


def draw_stage_column(
    ax,
    x0: float,
    y0: float,
    w: float,
    h: float,
    code_badge: str,
    badge_col: str,
    stage_title: str,
    stage_sub: str,
    sub_specs: list[tuple],
):
    rbox(ax, x0, y0, w, h, fc="#FAFBFD", ec=C_BORDER, lw=2.0, r=0.85, zorder=3)
    hdr_h = 3.45
    # Top header tint
    rbox(ax, x0 + 0.12, y0 + h - hdr_h, w - 0.24, hdr_h - 0.12, fc=C_HDR_BG, ec="none", lw=0.0, r=0.72, zorder=3)
    ax.plot([x0 + 0.15, x0 + w - 0.15], [y0 + h - hdr_h, y0 + h - hdr_h], color="#CFD6E0", lw=1.1, zorder=4)

    # Stage badge pill + title
    rbox(ax, x0 + 0.55, y0 + h - 1.85, 2.35, 1.35, fc=badge_col, ec="none", lw=0.0, r=0.35, zorder=5)
    ax.text(x0 + 1.725, y0 + h - 1.18, code_badge, ha="center", va="center", fontsize=8.0, fontweight="bold", color="#FFFFFF", zorder=6)
    ax.text(x0 + 3.18, y0 + h - 1.18, stage_title, ha="left", va="center", fontsize=8.45, fontweight="bold", color=C_TEXT, zorder=6)
    ax.text(x0 + w / 2, y0 + h - 2.72, stage_sub, ha="center", va="center", fontsize=6.55, color=C_MUTED, zorder=6)

    # Three stacked concrete sub-modules with vertical internal arrows
    sub_h = 6.32
    gap = 0.85
    top_sub_y = y0 + h - hdr_h - 0.58 - sub_h
    for idx, (icon_fn, acc, stitle, sl1, sl2) in enumerate(sub_specs):
        sy = top_sub_y - idx * (sub_h + gap)
        draw_submodule(ax, x0 + 0.55, sy, w - 1.10, sub_h, icon_fn, acc, stitle, sl1, sl2)
        if idx < len(sub_specs) - 1:
            arrow(ax, (x0 + w / 2, sy - 0.05), (x0 + w / 2, sy - gap + 0.06), col=acc, lw=1.45, ms=9.5, zorder=7)


def main() -> int:
    from scripts.r9.hd_schematic_renderer import crispen_raster_schematic, render_hd_sch_png

    sp_path = ROOT / "data/r7_bench/Bandgap-06/input.sp"
    if not sp_path.exists():
        sp_path = ROOT / "runs/r9/core40/verias/Bandgap-06/input.sp"
    am_png = Path("/home/antigravity/data_external/amschem_official_preds/Bandgap-06/prediction.png")
    vr_sch = ROOT / "runs/r9/core40/verias/Bandgap-06/final/design.sch"
    if not vr_sch.exists():
        vr_sch = ROOT / "runs/r9/core40/verias_zero/Bandgap-06/final/design.sch"

    sp_top_arr = render_spice_card_hd(sp_path, 560, 620, highlight_perm=True)
    sp_bot_arr = render_spice_card_hd(sp_path, 520, 860, highlight_perm=False)
    am_arr = np.array(crispen_raster_schematic(am_png, pad_px=8))
    vr_arr = np.array(render_hd_sch_png(vr_sch, zoom=3.6, crop_detached_rails=True, pad_px=10))

    fig, ax = plt.subplots(figsize=(15.2, 8.55), dpi=350)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56.2)
    ax.axis("off")

    # =========================================================================
    # TOP BAND: Diagnosed Bottlenecks
    # =========================================================================
    ax.text(
        50.0,
        55.15,
        "Diagnosed Bottlenecks: Unverified Coordinate & Detached-IR Generation",
        ha="center",
        va="center",
        fontsize=11.4,
        fontweight="bold",
        color=C_TEXT,
    )
    rbox(ax, 1.0, 38.0, 98.0, 16.0, fc="#FFFFFF", ec=C_SLATE, lw=1.75, ls=(0, (5.0, 3.2)), r=1.15, zorder=1)

    # Top-left SPICE Netlist card
    paste_image_in_box(
        ax, sp_top_arr, 2.1, 41.2, 14.8, 12.0,
        title="SPICE Netlist",
        badge_text="Card Order Unfixed",
        badge_col="#B45309",
        badge_bg="#FFF7ED",
    )
    arrow(ax, (17.05, 48.6), (21.65, 48.6), col=C_DARK, lw=2.0, ms=13.5)

    # Center Open-Loop Pipeline Frame
    rbox(ax, 21.8, 44.5, 56.4, 8.7, fc="#FAFBFD", ec=C_DARK, lw=2.05, r=0.75, zorder=3)
    ax.add_patch(Rectangle((21.95, 51.35), 56.1, 1.72, facecolor=C_HDR_BG, edgecolor="none", zorder=4))
    ax.plot([21.95, 78.05], [51.35, 51.35], color="#CFD6E0", lw=1.0, zorder=4)
    ax.text(
        50.0, 52.20,
        "Open-Loop Direct LLM / Custom JSON-IR Pipeline (~7 Agentic Calls, 153k Tokens)",
        ha="center", va="center", fontsize=8.3, fontweight="bold", color=C_TEXT, zorder=5,
    )

    # Sub-box I inside top center
    rbox(ax, 23.0, 45.25, 25.4, 5.55, fc="#FFFFFF", ec=C_SLATE, lw=1.2, ls=(0, (3.0, 2.0)), r=0.45, zorder=4)
    ax.text(35.7, 49.65, "Autoregressive Coordinate / JSON Predictor", ha="center", va="center", fontsize=7.4, fontweight="bold", color=C_TEXT, zorder=5)
    ax.text(35.7, 47.95, r"Tokens $\rightarrow$ Raw $(x_i, y_i)$ Slots & Wire Lists", ha="center", va="center", fontsize=6.7, color="#252E3A", zorder=5)
    ax.text(35.7, 46.30, "Consumes raw SPICE indices; ignores symbol pin offsets", ha="center", va="center", fontsize=6.25, color=C_MUTED, zorder=5)

    arrow(ax, (48.55, 48.0), (51.35, 48.0), col=C_DARK, lw=1.7, ms=11.5)

    # Sub-box II inside top center
    rbox(ax, 51.5, 45.25, 25.4, 5.55, fc="#FFFFFF", ec=C_SLATE, lw=1.2, ls=(0, (3.0, 2.0)), r=0.45, zorder=4)
    ax.text(64.2, 49.65, "Detached Custom IR & Open-Loop Renderer", ha="center", va="center", fontsize=7.4, fontweight="bold", color=C_TEXT, zorder=5)
    ax.text(64.2, 47.95, "No Native .sch Re-Netlisting | No VF2 LVS Gate", ha="center", va="center", fontsize=6.7, color=C_RED, zorder=5)
    ax.text(64.2, 46.30, "Cannot run ngspice round-trip or Virtuoso SKILL sign-off", ha="center", va="center", fontsize=6.25, color=C_MUTED, zorder=5)

    arrow(ax, (78.35, 48.6), (82.95, 48.6), col=C_DARK, lw=2.0, ms=13.5)

    # Top-right Unverified Output card
    paste_image_in_box(
        ax, am_arr, 83.1, 41.2, 14.8, 12.0,
        title="Unverified Output",
        badge_text="3 Cross | 17 Bends | JSON",
        badge_col=C_RED,
        badge_bg="#FEF2F2",
    )

    # Three Concrete Failure Sub-Boxes along bottom of Top Band
    bot_boxes = [
        (
            18.2, 38.75, 20.2, 4.55, icon_shuffle_index, C_AMBER,
            "(i) Index & Order Sensitivity",
            r"Shuffling $M_1 \leftrightarrow M_k$ flips $S_{\mathrm{rel}}$",
            (28.3, 43.35), (33.5, 44.45),
        ),
        (
            39.9, 38.75, 20.2, 4.55, icon_dogleg_mismatch, C_TEAL,
            "(ii) Slot-to-Pin Dogleg Bends",
            r"FET $(\pm 20,\mp 30)$ vs $R\,(0,\mp 30)$ jogs",
            (50.0, 43.35), (50.0, 44.45),
        ),
        (
            61.6, 38.75, 20.2, 4.55, icon_wire_overlap, C_RED,
            "(iii) Overlap & LVS Collapse",
            r"$R_{\mathrm{ov}}=0.475$ | 15–77% Invalid",
            (71.7, 43.35), (65.5, 44.45),
        ),
    ]
    for bx, by, bw, bh, ic_fn, acc, btitle, bline, p_from, p_to in bot_boxes:
        rbox(ax, bx, by, bw, bh, fc="#FFFFFF", ec=C_SLATE, lw=1.25, ls=(0, (3.2, 2.2)), r=0.50, zorder=4)
        ic_fn(ax, bx + 1.65, by + bh / 2, acc)
        ax.plot([bx + 3.15, bx + 3.15], [by + 0.45, by + bh - 0.45], color="#E4E8EE", lw=1.0, zorder=5)
        ax.text(bx + 3.45, by + bh - 1.32, btitle, ha="left", va="center", fontsize=7.35, fontweight="bold", color=C_TEXT, zorder=6)
        ax.text(bx + 3.45, by + 1.25, bline, ha="left", va="center", fontsize=6.45, color=C_MUTED, zorder=6)
        arrow(ax, p_from, p_to, col=C_SLATE, lw=1.45, ls=(0, (3.0, 2.0)), ms=10.0)

    # =========================================================================
    # BOTTOM BAND: Proposed Framework: VERIAS
    # =========================================================================
    ax.text(
        50.0,
        36.45,
        "Proposed Framework: VERIAS (Verifier-Guided Editor-Native Realization)",
        ha="center",
        va="center",
        fontsize=11.4,
        fontweight="bold",
        color=C_TEXT,
    )
    rbox(ax, 1.0, 0.75, 98.0, 34.55, fc="#FFFFFF", ec=C_SLATE, lw=1.75, ls=(0, (5.0, 3.2)), r=1.15, zorder=1)

    # Upper Parallel Trajectory Ribbon (Optional 1-Turn LLM Draft T_A & T_B)
    rbox(ax, 22.4, 31.60, 36.6, 2.80, fc="#F6F3FC", ec=C_VIOLET, lw=1.35, r=0.48, zorder=4)
    ax.text(
        40.7, 33.44,
        r"Optional 1-Turn Native .sch Draft (Prompted w/ $C_1$ Symmetry & Potential Hints)",
        ha="center", va="center", fontsize=7.05, fontweight="bold", color=C_VIOLET, zorder=6,
    )
    ax.text(
        40.7, 32.20,
        r"Emits Direct Candidate $\mathcal{T}_A$ ($\mathcal{S}_A$) + Implicit Topological Slot Relations $\mathcal{T}_B$ ($\hat{r}^x_{\mathrm{LLM}}, \hat{r}^y_{\mathrm{LLM}}$)",
        ha="center", va="center", fontsize=6.35, color="#3C2E6B", zorder=6,
    )
    # Feed from SPICE Input + C1 hints into Draft Ribbon
    ax.plot([7.5, 7.5, 22.25], [30.40, 33.00, 33.00], color=C_VIOLET, lw=1.45, zorder=5)
    arrow(ax, (21.8, 33.00), (22.35, 33.00), col=C_VIOLET, lw=1.45, ms=9.5)
    arrow(ax, (23.2, 30.45), (25.6, 31.55), col=C_BLUE, lw=1.35, ls=(0, (2.5, 1.8)), ms=9.0)
    # T_B drop arrow into C2
    arrow(ax, (41.4, 31.55), (41.4, 30.47), col=C_VIOLET, lw=1.55, ms=10.0)
    ax.text(42.0, 31.00, r"$\mathcal{T}_B$ Slots", ha="left", va="center", fontsize=6.3, fontweight="bold", color=C_VIOLET, zorder=7)
    # T_A bypass ribbon into C4 Candidate Pool
    ax.plot([59.05, 77.5], [33.00, 33.00], color=C_VIOLET, lw=1.55, zorder=5)
    arrow(ax, (77.5, 33.00), (77.5, 30.47), col=C_VIOLET, lw=1.55, ms=10.5)
    ax.text(68.3, 33.58, r"$\mathcal{T}_A$: Native .sch Draft Candidate ($\mathcal{S}_A$)", ha="center", va="center", fontsize=6.45, fontweight="bold", color=C_VIOLET, zorder=7)

    # Bottom-left SPICE Input card
    col_y0 = 3.70
    col_h = 26.70
    paste_image_in_box(
        ax, sp_bot_arr, 1.9, col_y0, 11.1, col_h,
        title="SPICE Input",
        badge_text="Flat / Hier .sp",
        badge_col=C_BLUE,
        badge_bg="#EFF6FF",
    )

    # Main deterministic arrow SPICE -> C1
    mid_y = col_y0 + col_h / 2
    arrow(ax, (13.12, mid_y), (14.68, mid_y), col=C_DARK, lw=2.05, ms=13.0)
    ax.text(13.90, mid_y + 1.25, r"$\mathcal{T}_C$", ha="center", va="center", fontsize=6.8, fontweight="bold", color=C_BLUE, zorder=7)

    # Four Detailed Stage Columns (C1, C2, C3, C4)
    col_w = 16.25

    # C1
    draw_stage_column(
        ax, 14.80, col_y0, col_w, col_h,
        "C1", C_BLUE, "Equivariant Prior", "Zero-Call Spectral & WL Convention",
        [
            (
                icon_laplacian_graph, C_BLUE,
                "Grounded Laplacians",
                r"$\mathbf{L}_{II}\mathbf{v}_I = -\mathbf{L}_{IB}\mathbf{v}_B,\; \mathbf{h}_I \in [0,1]$",
                "Sign-free VDD→GND & IN→OUT flow",
            ),
            (
                icon_wl_motif, C_TEAL,
                "1-WL Orbits & Motifs",
                "Diff-pair, mirror, cascode, latch",
                "Semantic port-polarity tie-break",
            ),
            (
                icon_five_heads, C_GREEN,
                "Antisymmetric 5-Head GBDT",
                r"$\hat{r}^x_{ij}, \hat{r}^y_{ij}, \hat{o}_i\!\in\!\{\mathrm{L,R}\}, \mathrm{axis}, \hat{p}_{\mathrm{lbl}}$",
                r"0.00012 perm. drift ($1{,}331\times\downarrow$)",
            ),
        ],
    )

    arrow(ax, (31.15, mid_y), (32.75, mid_y), col=C_DARK, lw=2.05, ms=13.0)

    # C2
    draw_stage_column(
        ax, 32.85, col_y0, col_w, col_h,
        "C2", C_AMBER, "Pin-Track Realizer", "Z2 CP-SAT & 10 px Sub-Slot Router",
        [
            (
                icon_z2_mirror, C_BLUE,
                "Z2 Mirror Slot CP-SAT",
                r"$c_a\!+\!c_b\!=\!2c_{\mathrm{axis}},\; r_a\!=\!r_b$",
                "Louvain island tiling for N > 50",
            ),
            (
                icon_pin_collinear, C_AMBER,
                "10 px Sub-Slot Pin-Align",
                r"Shifts $\delta x_i, \delta y_i \in \{0,\pm 10..\pm 30\}$",
                "Collinear FET-passive pin tracks",
            ),
            (
                icon_wire_restore, C_TEAL,
                "H6 Wire Restore & A*",
                "Restores continuous netXX wires",
                r"$\mathcal{O}(N\log N)$ corridor text-clear route",
            ),
        ],
    )

    arrow(ax, (49.20, mid_y), (50.80, mid_y), col=C_DARK, lw=2.05, ms=13.0)

    # C3
    draw_stage_column(
        ax, 50.90, col_y0, col_w, col_h,
        "C3", C_TEAL, "Surgical Refinement", "Verifier-Guided Convention & Tree Ops",
        [
            (
                icon_issue_audit, C_RED,
                "Geometric Issue Audit",
                r"$\mathcal{E}=\mathcal{E}_{\mathrm{ov}}\cup\mathcal{E}_{\mathrm{orient}}\cup\mathcal{E}_{\mathrm{sym}}\cup\mathcal{E}_{\mathrm{rt}}$",
                "Pinpoints overlaps, doglegs & flips",
            ),
            (
                icon_gate_repair, C_AMBER,
                "Symmetry & Orient Ops",
                "Z2 inward mirror / outward diff",
                r"Clears flips & overlap ($R_{\mathrm{ov}}\!=\!0$)",
            ),
            (
                icon_steiner_tree, C_TEAL,
                "Port & Lexicographic Gate",
                r"Boundary I/O track align ($\mathcal{O}_{\mathrm{port}}$)",
                r"Accepts iff $\Phi_{\mathrm{conv}}(\mathcal{S}') \prec_{\mathrm{lex}} \Phi_{\mathrm{conv}}(\mathcal{S})$",
            ),
        ],
    )

    arrow(ax, (67.25, mid_y), (68.85, mid_y), col=C_DARK, lw=2.05, ms=13.0)

    # C4
    draw_stage_column(
        ax, 68.95, col_y0, 15.85, col_h,
        "C4", C_GREEN, "MBR & EDA Gate", "Multi-Trajectory Native Sign-Off",
        [
            (
                icon_three_trajectories, C_VIOLET,
                "3-Trajectory Pool",
                r"$\{\mathcal{S}_A\text{ Draft}, \mathcal{S}_B\text{ C2/3}, \mathcal{S}_C\text{ Zero}\}$",
                "Decouples priors from validity",
            ),
            (
                icon_dual_pass_logic_gate, C_GREEN,
                "Dual-Pass xschem Gate",
                r"$\mathcal{I}(\widehat{\mathcal{N}},\mathcal{N})\!=\!1 \;\wedge\; R_{\mathrm{ov}}\!=\!0$",
                "Headless re-netlist + VF2 LVS",
            ),
            (
                icon_mbr_consensus, C_BLUE,
                "Multi-Metric MBR",
                r"$\max(\alpha U_{\mathrm{MBR}}\!+\!\beta L_{\mathrm{pr}}\!+\!\gamma\Phi_{\mathrm{conv}})$",
                "ngspice 42 & Virtuoso SKILL",
            ),
        ],
    )

    # Closed-Loop Verification Feedback Arrow cleanly below C3/C4 without touching borders!
    ax.plot([76.9, 76.9, 59.0], [col_y0 - 0.05, 2.38, 2.38], color=C_GREEN, lw=1.55, ls=(0, (3.5, 2.2)), zorder=6)
    arrow(ax, (59.0, 2.38), (59.0, col_y0 - 0.06), col=C_GREEN, lw=1.55, ls=(0, (3.5, 2.2)), ms=10.0)
    ax.text(
        67.95, 1.48,
        "Closed-Loop Headless xschem LVS & Zero-Overlap Verification Feedback",
        ha="center", va="center", fontsize=6.4, fontweight="bold", color=C_GREEN, zorder=7,
    )

    # Unobstructed Output Arrow C4 -> Certified xschem (full clear arrowhead!)
    arrow(ax, (84.92, mid_y), (86.68, mid_y), col=C_GREEN, lw=2.25, ms=14.0)

    # Bottom-right Certified xschem card (wider 11.4 units for crisp HD schematic legibility)
    paste_image_in_box(
        ax, vr_arr, 86.80, col_y0, 11.30, col_h,
        title="Certified .sch",
        badge_text="100% Valid | R_ov=0",
        badge_col=C_GREEN,
        badge_bg="#ECFDF5",
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_out = OUT_DIR / "fig2_verias_framework.png"
    pdf_out = OUT_DIR / "fig2_verias_framework.pdf"
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(pdf_out, bbox_inches="tight", pad_inches=0.04, dpi=350)
    fig.savefig(png_out, bbox_inches="tight", pad_inches=0.04, dpi=350)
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
    print(f"[fig2] Saved vector {pdf_out} and HD {png_out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
