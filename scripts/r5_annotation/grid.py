"""Zoomed crop of an image with a labelled pixel grid, to read coordinates precisely.

usage: python grid.py IMAGE x0 y0 x1 y1 [--step 50] [--scale 2] --out OUT.png
Coordinates are pixels of IMAGE (origin top-left, y down). Grid lines every --step px (thin, red), labels in IMAGE
pixels at the top and left border. Output is the crop scaled by --scale (default: so the long side is ~1600 px).
"""
import argparse
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("image")
ap.add_argument("x0", type=int); ap.add_argument("y0", type=int); ap.add_argument("x1", type=int); ap.add_argument("y1", type=int)
ap.add_argument("--step", type=int, default=0)
ap.add_argument("--scale", type=float, default=0)
ap.add_argument("--out", required=True)
a = ap.parse_args()
img = Image.open(a.image).convert("RGB")
x0, y0 = max(0, a.x0), max(0, a.y0)
x1, y1 = min(img.width, a.x1), min(img.height, a.y1)
crop = img.crop((x0, y0, x1, y1))
s = a.scale or min(4.0, 1600 / max(crop.width, crop.height))
step = a.step or max(10, int(round((max(crop.width, crop.height) / 16) / 10) * 10))
W, H = int(crop.width * s), int(crop.height * s)
big = crop.resize((W, H), Image.LANCZOS)
pad = 44
canvas = Image.new("RGB", (W + pad, H + pad), "white")
canvas.paste(big, (pad, pad))
d = ImageDraw.Draw(canvas)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
except Exception:
    f = ImageFont.load_default()
gx = (x0 // step + 1) * step if x0 % step else x0
while gx <= x1:
    X = pad + (gx - x0) * s
    d.line([(X, pad), (X, pad + H)], fill=(255, 0, 0), width=1)
    d.text((X - 12, 4), str(gx), fill=(200, 0, 0), font=f)
    gx += step
gy = (y0 // step + 1) * step if y0 % step else y0
while gy <= y1:
    Y = pad + (gy - y0) * s
    d.line([(pad, Y), (pad + W, Y)], fill=(255, 0, 0), width=1)
    d.text((2, Y - 7), str(gy), fill=(200, 0, 0), font=f)
    gy += step
canvas.save(a.out)
print(f"wrote {a.out}: crop ({x0},{y0})-({x1},{y1}) scale {s:.2f} grid step {step}px")
