"""Draw an annotation over its frame image to check it visually.

usage: python overlay.py ANNOTATION.json --out OUT.png [--image FRAME] [--max 1800]
Devices: magenta bbox + centre dot + netlist name; abstract symbols: orange; ports: blue square + net name;
symmetry axes: green dashed lines; rows: thin cyan lines through member centres.
"""
import argparse, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("annotation")
ap.add_argument("--image", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--max", type=int, default=1800)
a = ap.parse_args()
ann = json.loads(Path(a.annotation).read_text())
ip = Path(a.image or ann["image"])
if not ip.is_absolute():
    ip = ROOT / ip
img = Image.open(ip).convert("RGB")
# light background so marks are visible on dark (xschem) frames too
if sum(img.resize((1, 1)).getpixel((0, 0))) < 200:
    img = Image.eval(img, lambda v: 255 - v)
s = min(1.0, a.max / max(img.size)) if max(img.size) > a.max else max(1.0, 1000 / max(img.size))
img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
d = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
except Exception:
    f = ImageFont.load_default()
P = lambda p: (p[0] * s, p[1] * s)
centres = {}
for dv in ann.get("devices", []):
    c = dv.get("center")
    if not c:
        continue
    x, y = P(c)
    centres[dv["netlist_name"]] = (x, y)
    if dv.get("bbox"):
        b = dv["bbox"]
        d.rectangle([b[0] * s, b[1] * s, b[2] * s, b[3] * s], outline=(220, 0, 220), width=2)
    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(220, 0, 220))
    d.text((x + 6, y - 16), dv["netlist_name"], fill=(160, 0, 160), font=f)
for ab in ann.get("abstract_symbols", []) or []:
    if ab.get("center"):
        x, y = P(ab["center"])
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 140, 0))
        d.text((x + 6, y + 2), f"@{ab['id']}:{'+'.join(ab.get('netlist_devices', []))}", fill=(200, 100, 0), font=f)
for p in ann.get("ports", []) or []:
    if p.get("anchor"):
        x, y = P(p["anchor"])
        d.rectangle([x - 5, y - 5, x + 5, y + 5], outline=(0, 0, 255), width=2)
        d.text((x + 6, y + 4), f"{p['net']}[{p.get('side','')}]", fill=(0, 0, 200), font=f)
for sym in ann.get("symmetry", []) or []:
    c = sym.get("coord")
    if c is None:
        continue
    if sym.get("axis", "vertical") == "vertical":
        X = c * s
        for y in range(0, img.height, 16):
            d.line([(X, y), (X, y + 8)], fill=(0, 170, 0), width=2)
    else:
        Y = c * s
        for x in range(0, img.width, 16):
            d.line([(x, Y), (x + 8, Y)], fill=(0, 170, 0), width=2)
    for pr in sym.get("pairs", []):
        if pr[0] in centres and pr[1] in centres:
            d.line([centres[pr[0]], centres[pr[1]]], fill=(0, 170, 0), width=1)
img.save(a.out)
print(f"wrote {a.out} ({img.width}x{img.height}, scale {s:.3f})")
