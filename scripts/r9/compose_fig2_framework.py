"""Composite real dataset Bandgap-06 SPICE netlist and xschem/AMSchem schematics into the VERIAS framework diagram.

Reads:
  * Base diagram generated via `generate_image`:
    `/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/fbaa76ec-339a-4c9f-9efe-72f1ed4ef67e/verias_framework_white_1795864719231.jpg`
  * Real dataset SPICE netlist: `data/r7_bench/Bandgap-06/input.sp`
  * Real competitor unverified crossing schematic: `/home/antigravity/data_external/amschem_official_preds/Bandgap-06/prediction.png`
  * Real VERIAS xschem-certified schematic: `runs/r9/core40/verias/Bandgap-06/final/design.png`

Writes:
  * `paper/figures/fig2_verias_framework.png` (300 DPI)
  * `paper/figures/fig2_verias_framework.pdf`
  * Copies into `paper/{iccad2027,icml2027,neurips2027}/figures/`
"""
from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE_IMG = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "fbaa76ec-339a-4c9f-9efe-72f1ed4ef67e/verias_framework_white_1795864719231.jpg"
)
OUT_DIR = ROOT / "paper/figures"


def trim_white(im: Image.Image, pad: int = 8) -> Image.Image:
    im = im.convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg)
    bbox = diff.getbbox()
    if not bbox:
        return im
    return im.crop((
        max(0, bbox[0] - pad),
        max(0, bbox[1] - pad),
        min(im.width, bbox[2] + pad),
        min(im.height, bbox[3] + pad),
    ))


def find_frame_bbox(arr: np.ndarray, x_range: tuple[float, float], y_range: tuple[float, float]) -> tuple[int, int, int, int]:
    """Locate the exact gray rectangular border box within normalized (x_range, y_range)."""
    h, w, _ = arr.shape
    xa, xb = int(w * x_range[0]), int(w * x_range[1])
    ya, yb = int(h * y_range[0]), int(h * y_range[1])
    sub = arr[ya:yb, xa:xb].astype(np.int32)
    # Border pixels are mid-gray (~110..175 on all RGB channels with low saturation)
    gray_mask = (
        (sub[:, :, 0] < 205)
        & (sub[:, :, 0] > 75)
        & (np.abs(sub[:, :, 0] - sub[:, :, 1]) < 22)
        & (np.abs(sub[:, :, 1] - sub[:, :, 2]) < 22)
    )
    row_counts = gray_mask.sum(axis=1)
    col_counts = gray_mask.sum(axis=0)
    ys = np.where(row_counts > (xb - xa) * 0.35)[0]
    xs = np.where(col_counts > (yb - ya) * 0.35)[0]
    y0, y1 = ya + int(ys[0]), ya + int(ys[-1])
    x0, x1 = xa + int(xs[0]), xa + int(xs[-1])
    return x0, y0, x1, y1


def render_spice_card(spice_path: Path, target_w: int, target_h: int) -> Image.Image:
    """Render genuine dataset Bandgap-06 SPICE netlist lines at crisp high resolution."""
    lines = [ln.strip() for ln in spice_path.read_text().splitlines() if ln.strip() and not ln.strip().startswith("*")]
    # Keep real Bandgap-06 SPICE header and device cards
    sel = [l for l in lines if any(l.upper().startswith(p) for p in (".SUBCKT", "Q", "R", ".ENDS"))][:9]
    scale = 2
    W, H = target_w * scale, target_h * scale
    im = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    f_path = next((p for p in font_paths if Path(p).exists()), None)
    f_sz = max(13, min(22, int(H / max(9.5, len(sel) + 1.2))))
    font = ImageFont.truetype(f_path, f_sz) if f_path else ImageFont.load_default()
    hdr_font = ImageFont.truetype(font_paths[0], f_sz) if Path(font_paths[0]).exists() else font

    y = 8
    dr.text((10, y), "Bandgap-06.sp", fill=(25, 52, 78), font=hdr_font)
    y += f_sz + 6
    dr.line([(8, y - 2), (W - 8, y - 2)], fill=(205, 212, 220), width=2)
    for ln in sel:
        short = ln if len(ln) <= 24 else ln[:23] + "…"
        col = (0, 92, 155) if short.upper().startswith(".") else (34, 34, 34)
        dr.text((10, y), short, fill=col, font=font)
        y += f_sz + 3
        if y + f_sz > H - 4:
            break
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def paste_fit(canvas: Image.Image, patch: Image.Image, box: tuple[int, int, int, int], title: str, title_above: bool = False):
    x0, y0, x1, y1 = box
    dr = ImageDraw.Draw(canvas)
    # Clear interior of frame to pure #FFFFFF while keeping crisp #8C939E border
    dr.rectangle([x0, y0, x1, y1], fill=(255, 255, 255), outline=(140, 147, 158), width=3)

    f_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(f_bold, 15) if Path(f_bold).exists() else ImageFont.load_default()
    tb = dr.textbbox((0, 0), title, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    hdr_h = th + 8
    dr.rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + hdr_h], fill=(246, 248, 251))
    dr.line([(x0 + 2, y0 + hdr_h), (x1 - 2, y0 + hdr_h)], fill=(195, 202, 212), width=1)
    tx = x0 + ((x1 - x0) - tw) // 2
    dr.text((tx, y0 + 3), title, fill=(17, 17, 17), font=font)

    pad = 4
    cy0 = y0 + hdr_h + 2
    iw, ih = max(10, (x1 - x0) - 2 * pad), max(10, (y1 - cy0) - 2 * pad)
    pw, ph = patch.size
    sc = min(iw / pw, ih / ph)
    nw, nh = max(1, int(pw * sc)), max(1, int(ph * sc))
    rz = patch.resize((nw, nh), Image.Resampling.LANCZOS)
    px = x0 + pad + (iw - nw) // 2
    py = cy0 + pad + (ih - nh) // 2
    canvas.paste(rz, (px, py))


def main() -> int:
    base = Image.open(BASE_IMG).convert("RGB")
    arr = np.array(base)
    # Clean near-white JPEG compression artifacts (>246 -> 255) so background is pure #FFFFFF
    white_m = (arr[:, :, 0] > 246) & (arr[:, :, 1] > 246) & (arr[:, :, 2] > 246)
    arr[white_m] = [255, 255, 255]
    canvas = Image.fromarray(arr)

    b_tl = find_frame_bbox(arr, (0.08, 0.30), (0.08, 0.32))
    b_tr = find_frame_bbox(arr, (0.70, 0.93), (0.08, 0.32))
    b_bl = find_frame_bbox(arr, (0.01, 0.13), (0.56, 0.94))
    b_br = find_frame_bbox(arr, (0.87, 0.99), (0.56, 0.94))

    sp_path = ROOT / "runs/r9/core40/verias/Bandgap-06/input.sp"
    am_png = Path("/home/antigravity/data_external/amschem_official_preds/Bandgap-06/prediction.png")
    vr_png = ROOT / "runs/r9/core40/verias/Bandgap-06/final/design.png"
    if not vr_png.exists():
        vr_png = ROOT / "runs/r9/core40/verias_zero/Bandgap-06/final/design.png"

    sp_top = render_spice_card(sp_path, b_tl[2] - b_tl[0] - 8, b_tl[3] - b_tl[1] - 30)
    sp_bot = render_spice_card(sp_path, b_bl[2] - b_bl[0] - 8, b_bl[3] - b_bl[1] - 30)

    am_im = trim_white(Image.open(am_png), pad=4)
    vr_raw = Image.open(vr_png).convert("RGB")
    # Crop main Brokaw bandgap core (excluding detached far-left rail pin legend) for crisp legibility
    vr_im = trim_white(vr_raw.crop((int(vr_raw.width * 0.16), 0, vr_raw.width, vr_raw.height)), pad=4)
    # Slightly darken thin xschem strokes so they stay bold at single/double-column print scale
    vr_arr = np.array(vr_im)
    non_white = (vr_arr[:, :, 0] < 235) | (vr_arr[:, :, 1] < 235) | (vr_arr[:, :, 2] < 235)
    vr_arr[non_white] = (vr_arr[non_white].astype(np.float32) * 0.72).astype(np.uint8)
    vr_im = Image.fromarray(vr_arr)

    paste_fit(canvas, sp_top, b_tl, "SPICE Netlist")
    paste_fit(canvas, am_im, b_tr, "Unverified Output")
    paste_fit(canvas, sp_bot, b_bl, "SPICE Input")
    paste_fit(canvas, vr_im, b_br, "Certified xschem")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_out = OUT_DIR / "fig2_verias_framework.png"
    pdf_out = OUT_DIR / "fig2_verias_framework.pdf"
    canvas.save(png_out, dpi=(300, 300))

    fig_w = 7.2
    fig_h = fig_w * canvas.height / canvas.width
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=300)
    ax.imshow(np.array(canvas))
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(pdf_out, bbox_inches="tight", pad_inches=0.0, dpi=300)
    plt.close(fig)

    for venue in ("iccad2027", "icml2027", "neurips2027"):
        vdir = ROOT / "paper" / venue / "figures"
        vdir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(png_out, vdir / png_out.name)
        shutil.copyfile(pdf_out, vdir / pdf_out.name)
    print(f"[fig2] Saved {png_out} ({canvas.size}) and {pdf_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
