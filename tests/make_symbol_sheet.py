"""Emit a draw.io page with every library symbol (normal + flipH) for visual inspection."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from n2s.symbols import LIB, stencil_style, subckt_symbol  # noqa: E402

cells = []
x, y = 40, 40
syms = list(LIB.values()) + [subckt_symbol("TGATE", 5)]
for i, s in enumerate(syms):
    for flip in (False, True):
        style = stencil_style(s) + "html=1;strokeWidth=1.6;" + ("flipH=1;" if flip else "")
        cid = f"s{i}{'f' if flip else ''}"
        cells.append(f'<mxCell id="{cid}" value="{escape(s.name)}" style="{style}labelPosition=center;verticalLabelPosition=bottom;align=center;verticalAlign=top;fontSize=9;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x + (80 if flip else 0)}" y="{y}" width="{s.w}" height="{s.h}" as="geometry"/></mxCell>')
        # mark pins with tiny red dots
        for role, _ in s.pins.items():
            px, py = s.pin(role, x + (80 if flip else 0), y, flipH=flip)
            cells.append(f'<mxCell id="{cid}_{role}" value="" style="ellipse;fillColor=#ff0000;strokeColor=none;" vertex="1" parent="1">'
                         f'<mxGeometry x="{px - 2}" y="{py - 2}" width="4" height="4" as="geometry"/></mxCell>')
    x += 200
    if x > 1000:
        x, y = 40, y + 110
xml = ('<mxfile><diagram name="symbols"><mxGraphModel grid="1" gridSize="10"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
       + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
out = Path(sys.argv[1] if len(sys.argv) > 1 else "symbols.drawio")
out.write_text(xml, encoding="utf-8")
print("wrote", out)
