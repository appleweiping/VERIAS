"""Generate the method-overview figure as an editable draw.io file (exported to PDF on the server)."""
from pathlib import Path
from xml.sax.saxutils import escape

W = 1180
cells = []
nid = [0]


def box(x, y, w, h, html, fill="#F5F5F5", stroke="#555555", bold=False, dashed=False, fs=11):
    nid[0] += 1
    i = f"b{nid[0]}"
    style = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};fontSize={fs};arcSize=8;"
             f"spacing=4;verticalAlign=middle;" + ("fontStyle=1;" if bold else "") + ("dashed=1;" if dashed else ""))
    cells.append(f'<mxCell id="{i}" value="{escape(html)}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i


def arrow(a, b, label="", dashed=False, exit_=None, entry=None, pts=None, color="#333333"):
    nid[0] += 1
    i = f"e{nid[0]}"
    style = f"endArrow=block;endFill=1;html=1;rounded=0;strokeWidth=1.5;strokeColor={color};fontSize=10;edgeStyle=orthogonalEdgeStyle;"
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


y0, h = 40, 118
inp = box(10, y0 + 20, 92, 78, "<b>SPICE<br>netlist</b><br><font style='font-size:9px'>(+ optional<br>description)</font>", fill="#FFFFFF")
s1 = box(122, y0, 150, h, "<b>① Netlist analysis</b><br>parser · rails/ports<br>structure recognition:<br>diff pairs, mirrors,<br>cascodes, symmetry", fill="#E8F0FE", stroke="#4A72C4")
s2 = box(292, y0, 170, h, "<b>② LLM Schematic Intent</b><br>rail roles · port roles<br>functional blocks + order<br>symmetry · relations<br>label nets (JSON, validated)", fill="#FDF0E6", stroke="#D9822B")
s3 = box(482, y0, 180, h, "<b>③ Convention-aware placement</b><br>islands · CP-SAT:<br>current-flow rows, rail rows,<br>stacked columns, mirrored<br>pairs on axes, block cohesion", fill="#E7F5EA", stroke="#3C9A57")
s4 = box(682, y0, 160, h, "<b>④ Verified routing</b><br>grid A* with junction<br>semantics · negotiated<br>rip-up &amp; reroute ·<br>label fallback", fill="#E7F5EA", stroke="#3C9A57")
s5 = box(862, y0, 160, h, "<b>⑤ Emit + LVS check</b><br>editable draw.io<br>re-read → extract →<br>graph isomorphism<br>(safe-mode ladder)", fill="#F3E8FD", stroke="#8A4FC7")
out = box(1042, y0 + 20, 120, 78, "<b>Editable schematic</b><br>.drawio / SVG / PNG<br>exact connectivity", fill="#FFFFFF")
crit = box(560, y0 + 160, 300, 64, "<b>⑥ Critique &amp; refine</b> (VLM/LLM): rendered image + localized problems<br>(crossing net pairs, long nets) → revised intent; <i>accept only if better</i>", fill="#FDF0E6", stroke="#D9822B")
arrow(inp, s1)
arrow(s1, s2, "hints")
arrow(s2, s3, "soft constraints")
arrow(s3, s4)
arrow(s4, s5)
arrow(s5, out)
arrow(s5, crit, exit_=(0.5, 1), entry=(1, 0.5), pts=[(942, y0 + 192)])
arrow(crit, s2, dashed=True, exit_=(0, 0.5), entry=(0.5, 1), pts=[(377, y0 + 192)])
leg1 = box(122, y0 + 166, 150, 22, "deterministic, correct-by-construction", fill="#E7F5EA", stroke="#3C9A57", fs=9)
leg2 = box(122, y0 + 194, 150, 22, "LLM / VLM (semantic decisions only)", fill="#FDF0E6", stroke="#D9822B", fs=9)
xml = ('<mxfile host="n2s"><diagram name="pipeline"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
out_p = Path(__file__).with_name("pipeline.drawio")
out_p.write_text(xml, encoding="utf-8")
print("wrote", out_p)
