"""Server check of n2s.net_annotations on real selected drawings: certificate (reverify vs the original deck),
visibility, designer-fidelity inputs, before/after, with a plain read/write round trip as control."""
import glob
import json
import sys
from pathlib import Path

from n2s.designer_fidelity import layout_from_drawio
from n2s.drawio import read_drawio, to_drawio
from n2s.net_annotations import annotate_net_names
from n2s.render import to_svg
from n2s.reverify import reverify

FV4 = "/root/autodl-tmp/n2s/repo/results/round3b_final/formal_v4/inputs"
OUT = Path(sys.argv[1])
RUN = sys.argv[2] if len(sys.argv) > 2 else "/root/autodl-tmp/n2s/runs/r4_final/designer"   # designer run to check
OUT.mkdir(parents=True, exist_ok=True)
jobs = []
for pat in (f"{RUN}/*__rules__s0",
            f"{RUN}/*intents_k+skills__s0",
            "/root/autodl-tmp/n2s/runs/r4_pools/*__anchor_v3_twinE__s0"):
    jobs += sorted(glob.glob(pat))


def cert(rep):
    c = (rep.lint or {}).get("certificate", {}) if rep.lint else {}
    return {"verified": rep.verified, "visible_full": c.get("visible_full"),
            "issues": sorted({i.code for i in rep.issues})}


rows = []
for jd in jobs:
    row = json.loads(Path(jd, "row.json").read_text())
    cid = row["cid"]
    src = Path(jd) / f"cand_{row['selected_idx']:03d}.drawio"
    deck = f"{FV4}/{cid.removeprefix('al_')}.sp"
    tag = Path(jd).name[-40:].replace("+", "_")
    rt = OUT / f"{cid}__{tag}.rt.drawio"
    an = OUT / f"{cid}__{tag}.annot.drawio"
    sch = read_drawio(src.read_text(encoding="utf-8"), cid)
    rt.write_text(to_drawio(sch), encoding="utf-8")
    rec = annotate_net_names(sch)
    an.write_text(to_drawio(sch), encoding="utf-8")
    import cairosvg
    cairosvg.svg2png(bytestring=to_svg(sch, margin=10).encode(), write_to=str(an.with_suffix(".png")),
                     output_width=1000, background_color="white")
    c0, c1, c2 = cert(reverify(str(src), source=deck)), cert(reverify(str(rt), source=deck)), \
        cert(reverify(str(an), source=deck))
    l0, l2 = layout_from_drawio(src), layout_from_drawio(an)
    same_layout = l0.centers == l2.centers and l0.label_nets == l2.label_nets and l0.ports == l2.ports
    r = {"cid": cid, "job": Path(jd).name[-50:], "orig": c0, "roundtrip": c1, "annot": c2, "placed": len(rec["placed"]),
         "unplaced": rec["unplaced"], "skipped_named": rec["skipped_named"], "df_inputs_same": same_layout}
    rows.append(r)
    print(json.dumps(r), flush=True)
(OUT / "summary.json").write_text(json.dumps(rows, indent=1))
bad = [r for r in rows if r["annot"]["verified"] != r["orig"]["verified"] or
       r["annot"]["visible_full"] != r["roundtrip"]["visible_full"] or not r["df_inputs_same"]]
print("N", len(rows), "regressions", len(bad), "placed", sum(r["placed"] for r in rows),
      "unplaced", sum(len(r["unplaced"]) for r in rows))

# negative tests on one annotated file: a wrong node name and a detached node name must fail reverify
import re
an = sorted(OUT.glob("al_double_tail_sense_amplifier__*rules__s0.annot.drawio"))[0]
deck = f"{FV4}/double_tail_sense_amplifier.sp"
rep = reverify(str(an), source=deck)
print("checked", rep.lint.get("net_annotations"), "verified", rep.verified)
t = an.read_text(encoding="utf-8")
m = re.search(r'<object id="(netname_\d+)" label="([^"]+)"', t)
wrong = t.replace(f'label="{m.group(2)}"', 'label="VIN"', 1)
(OUT / "neg_wrong.drawio").write_text(wrong, encoding="utf-8")
r1 = reverify(str(OUT / "neg_wrong.drawio"), source=deck)
print("wrong-name:", r1.verified, sorted({i.code for i in r1.issues}))
g = re.search(r'(<object id="' + m.group(1) + r'".*?<mxGeometry x=")([\d.\-]+)(" y=")([\d.\-]+)', t, re.S)
far = t[:g.start(2)] + str(float(g.group(2)) + 400) + t[g.end(2):g.start(4)] + str(float(g.group(4)) + 400) + t[g.end(4):]
(OUT / "neg_far.drawio").write_text(far, encoding="utf-8")
r2 = reverify(str(OUT / "neg_far.drawio"), source=deck)
print("detached:", r2.verified, sorted({i.code for i in r2.issues}))
