"""Method-overview figure as an editable draw.io file (exported to PDF on the server with drawio_export.sh).
Round 2: final configuration (LLM decides label nets; engine does geometry; every candidate verified), ASCII-only text
(no Type-3 fallback fonts), all colors in the legend, >= 7 pt at 7 in width."""
from pathlib import Path
from xml.sax.saxutils import escape

cells = []
nid = [0]
FS = 12          # body font (px); canvas ~860 px wide -> ~7 pt at 7 in


def box(x, y, w, h, html, fill="#F5F5F5", stroke="#555555", dashed=False, fs=FS):
    nid[0] += 1
    i = f"b{nid[0]}"
    style = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};fontSize={fs};arcSize=8;"
             f"spacing=3;verticalAlign=middle;fontFamily=Helvetica;" + ("dashed=1;" if dashed else ""))
    cells.append(f'<mxCell id="{i}" value="{escape(html)}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i


def text(x, y, w, h, html, fs=FS, align="left"):
    nid[0] += 1
    i = f"t{nid[0]}"
    cells.append(f'<mxCell id="{i}" value="{escape(html)}" style="text;html=1;fontSize={fs};align={align};verticalAlign=middle;'
                 f'fontFamily=Helvetica;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def arrow(a, b, dashed=False, exit_=None, entry=None, pts=None, color="#333333", label=""):
    nid[0] += 1
    i = f"e{nid[0]}"
    style = (f"endArrow=block;endFill=1;html=1;rounded=0;strokeWidth=1.3;strokeColor={color};fontSize={FS - 1};"
             f"edgeStyle=orthogonalEdgeStyle;fontFamily=Helvetica;")
    if dashed:
        style += "dashed=1;"
    if exit_:
        style += f"exitX={exit_[0]};exitY={exit_[1]};exitDx=0;exitDy=0;"
    if entry:
        style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
    arr = ""
    if pts:
        arr = "<Array as=\"points\">" + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts) + "</Array>"
    cells.append(f'<mxCell id="{i}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}">'
                 f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')


BLUE, ORANGE, GREEN, PURPLE = ("#E8F0FE", "#4A72C4"), ("#FDF0E6", "#D9822B"), ("#E7F5EA", "#3C9A57"), ("#F3E8FD", "#8A4FC7")
T = "<b>{}</b><br>{}"
y0, h, G = 0, 84, 14
ws = [62, 122, 138, 128, 136, 136, 72]
xs = [0]
for w in ws[:-1]:
    xs.append(xs[-1] + w + G)
inp = box(xs[0], y0 + 14, ws[0], h - 28, "<b>SPICE<br>netlist</b>", fill="#FFFFFF")
s1 = box(xs[1], y0, ws[1], h, T.format("1 Analysis", "rails, ports, diff.<br>pairs, mirrors,<br>stacks, symmetry"), *BLUE)
s2 = box(xs[2], y0, ws[2], h, T.format("2 LLM intent", "which nets to draw<br>as <b>labels</b> (used);<br>roles, blocks,<br>relations (variants)"), *ORANGE)
s3 = box(xs[3], y0, ws[3], h, T.format("3 Candidates", "intent x 3 CP-SAT<br>seeds + rules-only<br>default"), *GREEN)
s4 = box(xs[4], y0, ws[4], h, T.format("4 Place + route", "current-flow rows,<br>stacks, mirror axes;<br>A* with junction rules,<br>rip-up and reroute"), *GREEN)
s5 = box(xs[5], y0, ws[5], h, T.format("5 Verify + select", "re-read draw.io file,<br>graph isomorphism,<br>port names; best<br>by fixed score"), *PURPLE)
out = box(xs[6], y0 + 14, ws[6], h - 28, "<b>Editable<br>schematic</b>", fill="#FFFFFF")
for a, b in ((inp, s1), (s1, s2), (s2, s3), (s3, s4), (s4, s5), (s5, out)):
    arrow(a, b)
cy = y0 + h + 18
crit = box(xs[3], cy, xs[5] + ws[5] - xs[3] - 40, 30,
           "<i>Variant (not used):</i> a VLM critiques the rendered drawing and the crossing net pairs and revises the intent; a revision is kept only if the score improves",
           fill="#FFFFFF", stroke="#D9822B", dashed=True, fs=FS - 1)
arrow(s5, crit, dashed=True, exit_=(0.5, 1), entry=(1, 0.5), pts=[(xs[5] + ws[5] / 2, cy + 15)], color="#D9822B")
arrow(crit, s2, dashed=True, exit_=(0, 0.5), entry=(0.5, 1), pts=[(xs[2] + ws[2] / 2, cy + 15)], color="#D9822B")
lx = 0
for (fill, stroke), lab in ((BLUE, "rule-based analysis"), (ORANGE, "LLM (semantic decisions)"),
                            (GREEN, "solver / router"), (PURPLE, "verification")):
    box(lx, cy + 36, 14, 12, "", fill=fill, stroke=stroke)
    text(lx + 18, cy + 32, 150, 20, lab, fs=FS - 1)
    lx += {"rule-based analysis": 132, "LLM (semantic decisions)": 168, "solver / router": 112, "verification": 100}[lab]
xml = ('<mxfile host="n2s"><diagram name="pipeline"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
out_p = Path(__file__).with_name("pipeline.drawio")
out_p.write_text(xml, encoding="utf-8")
print("wrote", out_p)
