"""Generate the method-overview figure as an editable draw.io file (exported to PDF on the server)."""
from pathlib import Path
from xml.sax.saxutils import escape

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


y0, h = 6, 112
G = 16  # gap between stages
T = "<b style='font-size:13px'>{}</b><br>{}"
xs = [0]
ws = [74, 132, 170, 146, 132, 136, 86]
for w in ws[:-1]:
    xs.append(xs[-1] + w + G)
inp = box(xs[0], y0 + 18, ws[0], h - 36, "<b style='font-size:13px'>SPICE<br>netlist</b>", fill="#FFFFFF")
s1 = box(xs[1], y0, ws[1], h, T.format("① Netlist analysis", "parse · rails/ports<br>recognize diff pairs,<br>mirrors, cascodes,<br>symmetry"), fill="#E8F0FE", stroke="#4A72C4", fs=12)
s2 = box(xs[2], y0, ws[2], h, T.format("② LLM Schematic Intent", "rail/port roles, blocks<br>+ order, symmetry,<br>relations, label nets<br>(validated JSON)"), fill="#FDF0E6", stroke="#D9822B", fs=12)
s3 = box(xs[3], y0, ws[3], h, T.format("③ CP-SAT placement", "islands · CP-SAT slots:<br>current-flow &amp; rail rows,<br>stacks, mirror axes,<br>block cohesion"), fill="#E7F5EA", stroke="#3C9A57", fs=12)
s4 = box(xs[4], y0, ws[4], h, T.format("④ Routing", "grid A*, junction<br>semantics, negotiated<br>rip-up &amp; reroute,<br>label fallback"), fill="#E7F5EA", stroke="#3C9A57", fs=12)
s5 = box(xs[5], y0, ws[5], h, T.format("⑤ Emit + LVS check", "draw.io → re-read →<br>extract → graph<br>isomorphism; safe-<br>mode pitch ladder"), fill="#F3E8FD", stroke="#8A4FC7", fs=12)
out = box(xs[6], y0 + 18, ws[6], h - 36, "<b style='font-size:13px'>Editable<br>schematic</b><br>exact by<br>construction", fill="#FFFFFF", fs=12)
cy = y0 + h + 22
crit = box(xs[3] - 40, cy, xs[5] - G - xs[3] + 40, 52, "<b style='font-size:13px'>⑥ Critique &amp; refine:</b> VLM sees the rendered image +<br>localized problems (crossing net pairs, long nets)<br>→ revised Intent; <i>accepted only if the score improves</i>", fill="#FDF0E6", stroke="#D9822B", fs=12)
arrow(inp, s1)
arrow(s1, s2)
arrow(s2, s3)
arrow(s3, s4)
arrow(s4, s5)
arrow(s5, out)
arrow(s5, crit, exit_=(0.5, 1), entry=(1, 0.5), pts=[(xs[5] + ws[5] / 2, cy + 26)])
arrow(crit, s2, dashed=True, exit_=(0, 0.5), entry=(0.5, 1), pts=[(xs[2] + ws[2] / 2, cy + 26)])
leg1 = box(xs[0], cy + 2, 190, 20, "deterministic, correct by construction", fill="#E7F5EA", stroke="#3C9A57", fs=11)
leg2 = box(xs[0], cy + 26, 190, 20, "LLM / VLM: semantic decisions only", fill="#FDF0E6", stroke="#D9822B", fs=11)
xml = ('<mxfile host="n2s"><diagram name="pipeline"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
out_p = Path(__file__).with_name("pipeline.drawio")
out_p.write_text(xml, encoding="utf-8")
print("wrote", out_p)
