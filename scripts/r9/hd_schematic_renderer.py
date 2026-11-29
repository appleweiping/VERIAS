"""Shared High-Definition Vector Schematic Renderer for Publication Figures & Interactive Web Assets."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.io import xschem as XS  # noqa: E402


def render_hd_sch_png(
    sch_path: Path,
    out_png: Path | None = None,
    zoom: float = 3.2,
    crop_detached_rails: bool = True,
    pad_px: int = 22,
) -> Image.Image:
    """Export `sch_path` via native `xschem --svg`, thicken strokes & typography to IEEE JSSC
    publication weight, optionally strip isolated far-left rail-legend pins, and rasterize cleanly."""
    sch_path = Path(sch_path).resolve()
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        tmp_svg = tdp / "raw.svg"
        XS.run_xschem(
            ["-r", "--svg", "--plotfile", str(tmp_svg), "-q", str(sch_path)],
            sch_dir=sch_path.parent,
            timeout=18,
            xvfb=True,
        )
        svg = tmp_svg.read_text()

        # Detect isolated far-left rail-port legend symbols (zero l1 copper wires attached)
        l1_xs = [
            float(m)
            for p in re.findall(r'<path class="l1" d="([^"]+)"', svg)
            for m in re.findall(r"[ML]([0-9.]+)\s+[0-9.]+", p)
        ]
        min_wire_x = min(l1_xs) if l1_xs else 0.0

        if crop_detached_rails and min_wire_x > 105.0:
            cutoff_x = min_wire_x - 42.0
            kept = []
            for ln in svg.splitlines():
                m_tr = re.search(r"translate\(([0-9.\-]+),", ln)
                if m_tr and float(m_tr.group(1)) < cutoff_x:
                    continue
                if ('class="l4"' in ln or 'class="l5"' in ln) and 'd="' in ln:
                    xs_p = [float(x) for x in re.findall(r"[ML]([0-9.\-]+)\s+[0-9.\-]+", ln)]
                    if xs_p and max(xs_p) < cutoff_x:
                        continue
                kept.append(ln)
            svg = "\n".join(kept)

        # Publication-weight high-contrast IEEE JSSC vector layer styling
        svg = re.sub(
            r"\.l1\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l1{ fill: #08337E; stroke: #08337E; stroke-linecap:round; stroke-linejoin:round; stroke-width: 3.75; }",
            svg,
        )
        svg = re.sub(
            r"\.l4\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l4{ fill: #0D1218; stroke: #0D1218; stroke-linecap:round; stroke-linejoin:round; stroke-width: 4.15; }",
            svg,
        )
        svg = re.sub(
            r"\.l5\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l5{ fill: #9E1818; stroke: #9E1818; stroke-linecap:round; stroke-linejoin:round; stroke-width: 3.35; }",
            svg,
        )
        svg = re.sub(
            r'(<circle class="l1"[^>]*r=")([0-9.]+)(")',
            lambda m: f'{m.group(1)}{float(m.group(2)) * 1.42:.2f}{m.group(3)}',
            svg,
        )

        def _upgrade_text(m: re.Match) -> str:
            tag = m.group(0)
            tag = tag.replace("#0044ee", "#08337E").replace("#222222", "#0D1218")
            tag = re.sub(
                r'font-size="([0-9.]+)"',
                lambda fm: (
                    f'font-size="{float(fm.group(1)) * 1.22:.2f}" '
                    f'font-weight="700" font-family="DejaVu Sans, Arial, sans-serif"'
                ),
                tag,
            )
            return tag

        svg = re.sub(r"<text [^>]+>", _upgrade_text, svg)

        m_wh = re.search(r'<svg([^>]*?)width="([0-9.]+)"\s+height="([0-9.]+)"', svg)
        if m_wh:
            w, h = float(m_wh.group(2)), float(m_wh.group(3))
            pad = 28.0
            svg = svg.replace(
                m_wh.group(0),
                f'<svg{m_wh.group(1)}width="{w + 2 * pad:.0f}" height="{h + 2 * pad:.0f}" '
                f'viewBox="{-pad:.1f} {-pad:.1f} {w + 2 * pad:.1f} {h + 2 * pad:.1f}"',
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
    # Gently dilate dark strokes with 3x3 MinFilter blended with original so thin 1px wires survive downsampling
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
