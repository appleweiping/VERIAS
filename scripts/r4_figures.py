"""Round 4: vector renders of saved drawings for the paper's qualitative figure.

usage: python scripts/r4_figures.py --out paper/r4/figs NAME=DRAWING.drawio [NAME=...]
Each drawing is read back from the saved file, its internal nodes are named (n2s.net_annotations; --no-names to skip)
and it is rendered by the project's SVG renderer to <out>/<NAME>.pdf.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main():
    from n2s.drawio import read_drawio
    from n2s.net_annotations import annotate_net_names
    from n2s.render import to_svg
    import cairosvg
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-names", action="store_true", help="do not name internal nodes (n2s.net_annotations)")
    ap.add_argument("items", nargs="+")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for it in a.items:
        name, _, path = it.partition("=")
        sch = read_drawio(Path(path).read_text(encoding="utf-8"), name)
        if not a.no_names:              # presentation only: node names are text cells, never connectivity
            annotate_net_names(sch)
        svg = to_svg(sch, margin=10)
        cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(out / f"{name}.pdf"))
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(out / f"{name}.png"), output_width=900,
                         background_color="white")
        print(name, "->", out / f"{name}.pdf")


if __name__ == "__main__":
    main()
