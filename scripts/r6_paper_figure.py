"""Round 6: the paper's qualitative figure - one test pair drawn by the rule engine, by our loop, and the official
drawing, side by side at equal height (pictures read from the run files, cropped to their content).

  python scripts/r6_paper_figure.py --run runs/r6_final --pair PAIR [--arms rules,plan_loop] --out paper/r6/figs/example.png
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


def _crop(im: Image.Image, pad: int = 12) -> Image.Image:
    im = im.convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def _png(run: Path, pair: str, arm: str) -> Path:
    d = run / pair / arm
    if (d / "design.json").exists():
        top = json.loads((d / "design.json").read_text())["top"]
        return d / "cells" / top / "final" / "drawing.png"
    return d / "final" / "drawing.png"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/r6_final")
    ap.add_argument("--pair", required=True)
    ap.add_argument("--arms", default="rules,plan_loop")
    ap.add_argument("--labels", default="(a) Rules (designer search),(b) Ours (Claude plan + loop),(c) Official drawing")
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--out", default="paper/r6/figs/example.png")
    a = ap.parse_args()
    run = Path(a.run)
    paths = [_png(run, a.pair, arm) for arm in a.arms.split(",")] + [Path(a.bench) / a.pair / "reference.png"]
    ims = []
    for p in paths:
        im = _crop(Image.open(p))
        s = a.height / im.height
        ims.append(im.resize((max(1, int(im.width * s)), a.height), Image.LANCZOS))
    gap, top = 40, 60
    W = sum(i.width for i in ims) + gap * (len(ims) - 1)
    out = Image.new("RGB", (W, a.height + top), "white")
    dr = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    x = 0
    for im, lab in zip(ims, a.labels.split(",")):
        out.paste(im, (x, top))
        dr.text((x + 4, 8), lab, fill="black", font=font)
        x += im.width + gap
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(a.out, optimize=True)
    print(f"{a.out}: {out.size}")


if __name__ == "__main__":
    main()
