"""Build a self-contained blinded pairwise-preference study page (single HTML file, images embedded).

  python scripts/make_human_study.py --run ../runs/A_ag_main --out ../runs/human_study/study.html

Raters open the file locally, enter an alias, rate ~36 pairs (A / B / about the same) and download their answers as
JSON. The prompt is identical to the VLM judge prompt. Method identities are hidden (pairs are referenced by
opaque ids); the key is written next to the HTML (study_key.json) and must NOT be shared with raters.
"""
import argparse
import base64
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_bench import load_set  # noqa: E402
from n2s.datasets import size_tier  # noqa: E402


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Schematic Readability Study</title>
<style>
:root{--bg:#fafafa;--fg:#1d1d1f;--muted:#666;--card:#fff;--line:#ddd;--acc:#2f6fdf}
@media (prefers-color-scheme:dark){:root{--bg:#1b1b1d;--fg:#eee;--muted:#aaa;--card:#26262a;--line:#3a3a3f;--acc:#6ea0ff}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1500px;margin:0 auto;padding:16px}
h1{font-size:20px;margin:4px 0 8px} .muted{color:var(--muted)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin:12px 0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px} @media (max-width:900px){.pair{grid-template-columns:1fr}}
.pane{border:1px solid var(--line);border-radius:8px;background:#fff;padding:6px;text-align:center}
.pane img{max-width:100%;height:auto;display:block;margin:0 auto}
.tag{font-weight:600;color:#111;margin:2px 0 6px}
.btns{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin-top:12px}
button{font:inherit;padding:10px 18px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
button.primary{background:var(--acc);color:#fff;border-color:var(--acc)}
input,textarea{font:inherit;padding:8px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
textarea{width:100%;box-sizing:border-box} progress{width:100%}
</style></head><body><main>
<h1>Which schematic would you rather use?</h1>
<p class="muted">Each screen shows two drawings of the <b>same</b> transistor-level circuit (device names match). Pick the drawing you
would rather put in a textbook or a design review, using your own judgement of readability. Please ignore differences in symbol
artwork. There are no right answers; about 10&ndash;15 minutes. Your answers stay on your computer until you download and send them.</p>
<div id="start" class="card"><label>Your alias (any nickname): <input id="alias" maxlength="40"></label>
<label style="margin-left:12px">Analog design experience: <select id="exp"><option value="">choose</option><option>student (&lt;1 yr)</option>
<option>1-3 yrs</option><option>3-10 yrs</option><option>&gt;10 yrs</option></select></label>
<div class="btns"><button class="primary" id="go">Start</button></div></div>
<div id="task" class="card" hidden><progress id="prog" value="0" max="1"></progress><p class="muted" id="cnt"></p>
<div class="pair"><div class="pane"><div class="tag">A</div><img id="ia" alt="drawing A"></div>
<div class="pane"><div class="tag">B</div><img id="ib" alt="drawing B"></div></div>
<div class="btns"><button data-v="A">A is better</button><button data-v="tie">About the same</button><button data-v="B">B is better</button></div>
<p><textarea id="note" rows="2" placeholder="optional comment"></textarea></p></div>
<div id="done" class="card" hidden><p>Thank you! Please download your answers and send the file back.</p>
<div class="btns"><button class="primary" id="dl">Download answers (JSON)</button></div></div>
</main><script>
const IMGS=__IMGS__, PAIRS=__PAIRS__, PER=__PER__;
let order=[],i=0,ans=[],t0=0,alias="";
function rng(seed){let h=2166136261;for(const c of seed)h=Math.imul(h^c.charCodeAt(0),16777619);return()=>{h^=h<<13;h^=h>>>17;h^=h<<5;return((h>>>0)%1e9)/1e9}}
document.getElementById("go").onclick=()=>{alias=document.getElementById("alias").value.trim();if(!alias){alert("Please enter an alias");return}
 const r=rng(alias);const groups={};PAIRS.forEach(p=>(groups[p.g]=groups[p.g]||[]).push(p));
 order=[];Object.entries(groups).forEach(([k,g])=>{g=g.slice().sort(()=>r()-0.5);order.push(...g.slice(0,(PER[k]||0)))});
 order=order.sort(()=>r()-0.5).map(p=>({...p,flip:r()<0.5}));
 document.getElementById("start").hidden=true;document.getElementById("task").hidden=false;show()};
function show(){if(i>=order.length){document.getElementById("task").hidden=true;document.getElementById("done").hidden=false;return}
 const p=order[i];document.getElementById("ia").src=IMGS[p.flip?p.y:p.x];document.getElementById("ib").src=IMGS[p.flip?p.x:p.y];
 document.getElementById("prog").max=order.length;document.getElementById("prog").value=i;
 document.getElementById("cnt").textContent=`Pair ${i+1} of ${order.length}`;document.getElementById("note").value="";t0=performance.now();window.scrollTo(0,0)}
document.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>{const p=order[i];const v=b.dataset.v;
 const pick=v==="tie"?"tie":((v==="A")!==p.flip?"x":"y");
 ans.push({pair:p.id,shown_left:p.flip?"y":"x",choice:v,preferred:pick,ms:Math.round(performance.now()-t0),note:document.getElementById("note").value});i++;show()});
document.getElementById("dl").onclick=()=>{const blob=new Blob([JSON.stringify({alias,experience:document.getElementById("exp").value,
 when:new Date().toISOString(),answers:ans},null,1)],{type:"application/json"});const a=document.createElement("a");
 a.href=URL.createObjectURL(blob);a.download=`study_${alias.replace(/[^\w-]/g,"_")}.json`;a.click()};
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="../runs/A3_test:ag_test,../runs/A3_align:align_main",
                    help="comma list of run_dir:set (round 2: held-out AG + ALIGN)")
    ap.add_argument("--align-core", default="../results_v2/align_core.json")
    ap.add_argument("--ours", default="agent_labels")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--quota", default="weave=10,elk=5,rules_bon=10,rules_bonl=5", help="pairs per rater per baseline")
    ap.add_argument("--per-tier", type=int, default=15)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    quota = {k: int(v) for k, v in (x.split("=") for x in a.quota.split(","))}
    rng = random.Random(7)
    core = set(json.loads(Path(a.align_core).read_text())["core"]) if Path(a.align_core).exists() else None
    imgs, pairs, key = {}, [], {}
    for spec in a.runs.split(","):
        run, set_name = spec.split(":")
        art = Path(run) / "artifacts"
        items = load_set(set_name, 30, 1 if set_name == "ag_test" else 0)
        if set_name.startswith("align"):
            pick = [it for it in items if core is None or it["id"] in core]
        else:
            pick = []
            for tier in ("M(11-25)", "L(26-45)"):
                cands = [it for it in items if size_tier(len(it["circuit"].devices)) == tier]
                rng.shuffle(cands)
                pick += cands[: a.per_tier]
        for it in pick:
            cid = it["id"]

            def img(m, tag):
                f = art / f"{cid}__{m}__{tag}.png"
                if not f.exists():
                    return None
                k = hashlib.sha1(f"{cid}{m}".encode()).hexdigest()[:10]
                imgs[k] = "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()
                return k
            ox = img(a.ours, a.model)
            if ox is None:
                continue
            for bm in quota:
                oy = img(bm, bm)
                if oy is None:
                    continue
                pid = hashlib.sha1(f"{cid}|{bm}".encode()).hexdigest()[:12]
                g = hashlib.sha1(bm.encode()).hexdigest()[:4]                 # opaque group tag
                pairs.append({"id": pid, "x": ox, "y": oy, "g": g})
                key[pid] = {"circuit": cid, "x": "ours", "y": bm, "n_dev": len(it["circuit"].devices), "set": set_name}
    per = {hashlib.sha1(bm.encode()).hexdigest()[:4]: q for bm, q in quota.items()}
    html = (PAGE.replace("__IMGS__", json.dumps(imgs)).replace("__PAIRS__", json.dumps(pairs))
            .replace("__PER__", json.dumps(per)))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    (out.parent / "study_key.json").write_text(json.dumps(key, indent=1))
    print(f"{len(pick)} circuits, {len(pairs)} pairs, {len(imgs)} images, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
