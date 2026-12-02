"""Shared High-Definition IEEE JSSC Vector Schematic Renderer for Publication Figures & Interactive Web Assets."""
from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.io import xschem as XS  # noqa: E402
from n2s.netlist import is_ground_by_name, is_supply_by_name  # noqa: E402


def _strip_redundant_rail_iopins(sch_text: str) -> str:
    """When a schematic already has `n2s_vdd.sym`/`n2s_gnd.sym` power/ground markers (or off-sheet legend pins),
    strip redundant `n2s_iopin.sym` / `n2s_ipin.sym` / `n2s_opin.sym` instances for supply/ground nets in a
    temporary copy used ONLY for visual SVG rendering so rail port legends never clutter the drawing."""
    lines = sch_text.splitlines()
    rail_markers = set()
    wire_pts: set[tuple[int, int]] = set()
    for ln in lines:
        if ln.startswith("N "):
            parts = ln.split()
            if len(parts) >= 5:
                try:
                    x1, y1, x2, y2 = int(float(parts[1])), int(float(parts[2])), int(float(parts[3])), int(float(parts[4]))
                    wire_pts.add((x1, y1))
                    wire_pts.add((x2, y2))
                except ValueError:
                    pass
        elif ln.startswith("C {n2s_vdd.sym}") or ln.startswith("C {n2s_gnd.sym}"):
            m_lab = re.search(r"\blab=([^\s}]+)", ln)
            if m_lab:
                rail_markers.add(m_lab.group(1).strip('"'))

    max_wy = max((pt[1] for pt in wire_pts), default=-99999)
    out = []
    for ln in lines:
        if ln.startswith(("C {n2s_iopin.sym}", "C {n2s_ipin.sym}", "C {n2s_opin.sym}")):
            parts = ln.split()
            m_lab = re.search(r"\blab=([^\s}]+)", ln)
            lab = m_lab.group(1).strip('"') if m_lab else ""
            try:
                px, py = int(float(parts[2])), int(float(parts[3]))
            except (IndexError, ValueError):
                px, py = -99999, -99999
            is_rail_lab = bool(lab and (lab in rail_markers or is_supply_by_name(lab) or is_ground_by_name(lab)))
            # Strip detached off-sheet legend pins or redundant rail pins when rail markers exist
            if (px, py) not in wire_pts and (is_rail_lab or py > max_wy + 60):
                continue
            if is_rail_lab and rail_markers:
                continue
        out.append(ln)
    return "\n".join(out) + "\n"


def _annotate_subckt_sym_lines(sym_lines: list[str]) -> list[str]:
    """Add crisp interior pin-role labels (e.g., `Vinp`, `Vinn`, `Vout`, `p0..pk`) inside subcircuit rectangle symbols."""
    existing_t = {m.group(1) for sl in sym_lines for m in [re.search(r"^T \{([^}]+)\}", sl)] if m}
    box_xs: list[float] = []
    for sl in sym_lines:
        if sl.startswith("L 4 "):
            lp = sl.split()
            if len(lp) >= 6:
                x1, y1, x2, y2 = float(lp[2]), float(lp[3]), float(lp[4]), float(lp[5])
                if abs(y1 - y2) < 1e-6 and abs(x2 - x1) >= 35.0:
                    box_xs.extend([x1, x2])
    bx0 = min(box_xs) if box_xs else 10.0
    bx1 = max(box_xs) if box_xs else 50.0
    bmid = 0.5 * (bx0 + bx1)
    bw = bx1 - bx0
    extra_t: list[str] = []
    for sl in sym_lines:
        if sl.startswith("B 5 "):
            sp = sl.split()
            m_nm = re.search(r"\bname=([^\s}]+)", sl)
            if len(sp) >= 6 and m_nm:
                p_lbl = m_nm.group(1)
                if p_lbl in existing_t:
                    continue
                xc = 0.5 * (float(sp[2]) + float(sp[4]))
                yc = 0.5 * (float(sp[3]) + float(sp[5]))
                pad_in = max(8.5, min(18.0, 0.14 * bw + 3.5 * min(4, len(p_lbl))))
                tx = (bx0 + pad_in) if xc < bmid else (bx1 - pad_in)
                ty = yc - 4.0
                fs = 0.135 if bw >= 80.0 else 0.13
                extra_t.append(f"T {{{p_lbl}}} {tx:.1f} {ty:.1f} 0 0 {fs:.3g} {fs:.3g} {{hcenter=true}}")
    return sym_lines + extra_t


def _stage_labeled_subckt_syms(sch_text: str, tdp: Path) -> None:
    """Annotate both local subcircuit `.sym` files in `tdp` and referenced house `n2s_sub<n>.sym` files
    with crisp interior pin labels so subcircuit blocks explicitly display terminal roles under any flip."""
    for local_sym in sorted(tdp.glob("*.sym")):
        txt = local_sym.read_text()
        if "type=subcircuit" in txt or "n2s_kind=subckt" in txt:
            local_sym.write_text("\n".join(_annotate_subckt_sym_lines(txt.splitlines())) + "\n")

    house_dir = ROOT / "src/n2s/io/house_symbols"
    for sym_name in sorted(set(re.findall(r"C \{(n2s_sub\d+\.sym)\}", sch_text))):
        if (tdp / sym_name).exists() or not (house_dir / sym_name).exists():
            continue
        sym_lines = (house_dir / sym_name).read_text().splitlines()
        (tdp / sym_name).write_text("\n".join(_annotate_subckt_sym_lines(sym_lines)) + "\n")


def render_hd_sch_png(
    sch_path: Path,
    out_png: Path | None = None,
    zoom: float = 3.8,
    crop_detached_rails: bool = True,
    pad_px: int = 24,
) -> Image.Image:
    """Export `sch_path` via native `xschem --svg` with IEEE JSSC textbook styling:
      * Hides CAD pin grab-boxes (`.l5`), eliminating red/pink squares on terminals;
      * Separates filled arrowheads (`stroke-width: 0.65; stroke-linejoin: miter`) from stroked symbol leads so BJT/MOS
        arrows remain razor-sharp;
      * Uses crisp solder junction dots (`r * 0.88`, `stroke: none`) rather than oversized circles;
      * Preserves exact `xschem` text anchor calibration (`1.0x` scale) and expands SVG `viewBox` across all paths,
        circles, polygons, and `<text>` extents so zero port or device names ever drift into wires or clip at edges.
    """
    sch_path = Path(sch_path).resolve()
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        # Stage a render-clean copy of the .sch (plus any local block .sym files in sch_path.parent)
        for sym_f in sch_path.parent.glob("*.sym"):
            (tdp / sym_f.name).write_text(sym_f.read_text())
        raw_sch_txt = sch_path.read_text()
        _stage_labeled_subckt_syms(raw_sch_txt, tdp)
        clean_sch = tdp / sch_path.name
        clean_sch.write_text(_strip_redundant_rail_iopins(raw_sch_txt) if crop_detached_rails else raw_sch_txt)

        tmp_svg = tdp / "raw.svg"
        XS.run_xschem(
            ["-r", "--svg", "--plotfile", str(tmp_svg), "-q", str(clean_sch)],
            sch_dir=tdp,
            timeout=18,
            xvfb=True,
        )
        svg = tmp_svg.read_text()

        # IEEE JSSC publication styling: dark charcoal symbols, deep navy-slate wires, hidden pin hit-boxes (.l5)
        svg = re.sub(
            r"\.l1\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l1{ fill: #111827; stroke: #111827; stroke-linecap:round; stroke-linejoin:round; stroke-width: 2.15; }",
            svg,
        )
        svg = re.sub(
            r"\.l4\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l4{ fill: #0B0F17; stroke: #0B0F17; stroke-linecap:round; stroke-linejoin:round; stroke-width: 2.50; }",
            svg,
        )
        svg = re.sub(
            r"\.l5\{[^}]*?\}",
            ".l5{ display: none; opacity: 0; stroke-width: 0; }",
            svg,
        )

        # Keep filled polygon arrowheads (MOS/BJT/Diode) razor-sharp with mitered crisp edges instead of round bloat
        svg = re.sub(
            r'<polygon class="l4"',
            '<polygon class="l4" style="stroke-width:0.65;stroke-linejoin:miter;"',
            svg,
        )
        svg = re.sub(
            r'(<path class="l4"\s+style="fill:#[0-9a-fA-F]+;")',
            r'\1 stroke-width="0.65" stroke-linejoin="miter"',
            svg,
        )

        # Clean, proportional IEEE JSSC solder junction dots (no fat stroke halo; deduplicate near-coincident dots)
        seen_dots: list[tuple[float, float]] = []

        def _clean_dot(m: re.Match) -> str:
            tag = m.group(0)
            mcx = re.search(r'cx="([0-9.\-]+)"', tag)
            mcy = re.search(r'cy="([0-9.\-]+)"', tag)
            mr = re.search(r'r="([0-9.\-]+)"', tag)
            if not (mcx and mcy and mr):
                return tag
            cx, cy, r = float(mcx.group(1)), float(mcy.group(1)), float(mr.group(1))
            if any(abs(cx - ox) + abs(cy - oy) < 4.5 for ox, oy in seen_dots):
                return ""
            seen_dots.append((cx, cy))
            r_new = max(2.4, min(3.4, r * 0.90))
            return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_new:.2f}" fill="#0B0F17" stroke="none"/>'

        svg = re.sub(r'<circle class="l1"[^>]*/>', _clean_dot, svg)

        # Preserve exact xschem 1.0x font metrics (zero rightward drift into wires!) with crisp semi-bold sans-serif
        def _upgrade_text(m: re.Match) -> str:
            tag = m.group(0)
            tag = tag.replace("#0044ee", "#0F294A").replace("#222222", "#0B0F17").replace("#ff0000", "#0B0F17")
            tag = re.sub(
                r'font-family="[^"]*"',
                'font-family="DejaVu Sans, Arial, Helvetica, sans-serif"',
                tag,
            )
            if "font-family=" not in tag:
                tag = tag[:-1] + ' font-family="DejaVu Sans, Arial, Helvetica, sans-serif">'
            if "font-weight=" not in tag:
                tag = tag[:-1] + ' font-weight="600">'
            return tag

        svg = re.sub(r"<text [^>]+>", _upgrade_text, svg)

        # Compute full geometric + typographic bounding box so zero port/device labels ever clip at any edge
        xs_all: list[float] = []
        ys_all: list[float] = []
        for d_attr in re.findall(r'\bd="([^"]+)"', svg):
            for mx, my in re.findall(r"[ML]([0-9.\-]+)\s+([0-9.\-]+)", d_attr):
                xs_all.append(float(mx))
                ys_all.append(float(my))
        for pts_attr in re.findall(r'\bpoints="([^"]+)"', svg):
            for mx, my in re.findall(r"([0-9.\-]+)[,\s]+([0-9.\-]+)", pts_attr):
                xs_all.append(float(mx))
                ys_all.append(float(my))
        for m_c in re.finditer(r'<circle[^>]*cx="([0-9.\-]+)"[^>]*cy="([0-9.\-]+)"[^>]*r="([0-9.\-]+)"', svg):
            cx, cy, r = float(m_c.group(1)), float(m_c.group(2)), float(m_c.group(3))
            xs_all.extend([cx - r, cx + r])
            ys_all.extend([cy - r, cy + r])
        for m_t in re.finditer(
            r'<text[^>]*transform="translate\(([0-9.\-]+),([0-9.\-]+)\)"[^>]*font-size="([0-9.\-]+)"[^>]*>(.*?)</text>',
            svg,
        ):
            tx, ty, fs = float(m_t.group(1)), float(m_t.group(2)), float(m_t.group(3))
            txt = html.unescape(re.sub(r"<[^>]+>", "", m_t.group(4))).strip()
            if txt:
                est_w = max(fs * 1.2, len(txt) * fs * 0.72)
                xs_all.extend([tx - 8.0, tx + est_w + 10.0])
                ys_all.extend([ty - fs * 1.25, ty + fs * 0.45])

        m_wh = re.search(r'<svg([^>]*?)width="([0-9.\-]+)"\s+height="([0-9.\-]+)"', svg)
        if m_wh:
            w0, h0 = float(m_wh.group(2)), float(m_wh.group(3))
            xmin = min([0.0] + xs_all) - 36.0
            ymin = min([0.0] + ys_all) - 36.0
            xmax = max([w0] + xs_all) + 36.0
            ymax = max([h0] + ys_all) + 36.0
            vw = max(64.0, xmax - xmin)
            vh = max(64.0, ymax - ymin)
            svg = re.sub(r'\s+viewBox="[^"]*"', "", svg, count=1)
            svg = svg.replace(
                m_wh.group(0),
                f'<svg{m_wh.group(1)}width="{vw:.0f}" height="{vh:.0f}" '
                f'viewBox="{xmin:.1f} {ymin:.1f} {vw:.1f} {vh:.1f}"',
                1,
            )

        up_svg = tdp / "upgraded.svg"
        up_svg.write_text(svg)
        raw_png = tdp / "out.png"
        subprocess.run(
            ["rsvg-convert", "-z", str(zoom), "-b", "white", str(up_svg), "-o", str(raw_png)],
            check=True,
        )
        im = Image.open(raw_png).convert("RGB")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bb = ImageChops.difference(im, bg).getbbox()
        if bb:
            im = im.crop((
                max(0, bb[0] - pad_px),
                max(0, bb[1] - pad_px),
                min(im.width, bb[2] + pad_px),
                min(im.height, bb[3] + pad_px),
            ))
        if out_png is not None:
            Path(out_png).parent.mkdir(parents=True, exist_ok=True)
            im.save(out_png, optimize=True)
        return im


def crispen_raster_schematic(png_path: Path, pad_px: int = 14) -> Image.Image:
    """Trim, darken faint 1-px hairlines, and gently thicken strokes on external raster schematics
    (e.g. AMSchem/reference PNGs) so every symbol and wire remains crystal-clear at two-column print scale."""
    import numpy as np

    im = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).getbbox()
    if bb:
        im = im.crop((
            max(0, bb[0] - pad_px),
            max(0, bb[1] - pad_px),
            min(im.width, bb[2] + pad_px),
            min(im.height, bb[3] + pad_px),
        ))
    dilated = im.filter(ImageFilter.MinFilter(3))
    arr_o = np.array(im, dtype=np.float32)
    arr_d = np.array(dilated, dtype=np.float32)
    blended = 0.52 * arr_o + 0.48 * arr_d
    white_m = (blended[:, :, 0] > 246) & (blended[:, :, 1] > 246) & (blended[:, :, 2] > 246)
    blended[white_m] = 255.0
    ink = ~white_m
    blended[ink] = np.clip((blended[ink] - 255.0) * 1.28 + 255.0, 0.0, 255.0)
    out = Image.fromarray(blended.astype(np.uint8))
    out = out.filter(ImageFilter.UnsharpMask(radius=1.0, percent=130, threshold=3))
    return out
