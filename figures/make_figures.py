"""Paper figures (run on the server from the dev dir):
  teaser_<method>.pdf  — one real design drawn by Weave / ELK / ANCHOR (same renderer, vector PDF)
  scalability.pdf      — crossings and wall time vs. device count (AG + ALIGN), per method
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cairosvg  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from n2s.drawio import read_drawio  # noqa: E402
from n2s.render import to_svg  # noqa: E402

RUNS = Path("../runs")
OUT = Path("../runs/figures")
OUT.mkdir(parents=True, exist_ok=True)
COL = {"agent_vis": "#D9822B", "rules_bon": "#3C9A57", "weave": "#4A72C4", "elk": "#8A8A8A"}
LBL = {"agent_vis": "ANCHOR", "rules_bon": "Rules-BoN", "weave": "Weave", "elk": "ELK"}


def load(run):
    p = RUNS / run / "results_rescored.jsonl"
    if not p.exists():
        p = RUNS / run / "results.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def teaser(cid="al_telescopic_ota_with_bias"):
    rows = {r["method"]: r for r in load("A2_align") if r["id"] == cid}
    for m, tag in (("weave", "weave"), ("elk", "elk"), ("agent_vis", "claude-sonnet-5")):
        f = RUNS / "A2_align" / "artifacts" / f"{cid}__{m}__{tag}.drawio"
        if not f.exists():
            print("missing", f)
            continue
        sch = read_drawio(f.read_text(encoding="utf-8"))
        svg = to_svg(sch)
        cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(OUT / f"teaser_{m}.pdf"))
        r = rows.get(m, {})
        print(m, "crossings", r.get("crossings"), "bends", r.get("bends"), "exact", r.get("exact_nobulk"))


def scalability():
    rows = load("A2_ag_main") + load("A2_align")
    plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 6, "ytick.labelsize": 6})
    fig, ax = plt.subplots(1, 2, figsize=(3.45, 1.65))
    for m in ("weave", "elk", "rules_bon", "agent_vis"):
        pts = sorted((r["n_dev"], r["crossings"], r["wall"]) for r in rows
                     if r["method"] == m and r.get("exact_nobulk") and "error" not in r and r.get("model") in ("-", "claude-sonnet-5"))
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ax[0].scatter(xs, [p[1] + 1 for p in pts], s=3, alpha=0.55, lw=0, color=COL[m], label=LBL[m])
        ax[1].scatter(xs, [p[2] for p in pts], s=3, alpha=0.55, lw=0, color=COL[m], label=LBL[m])
    for a, yl in zip(ax, ("crossings + 1", "wall time (s)")):
        a.set_xscale("log")
        a.set_yscale("log")
        a.set_xlabel("devices")
        a.set_ylabel(yl)
        a.grid(alpha=0.3, which="both", lw=0.4)
    ax[0].legend(fontsize=5.5, frameon=False, markerscale=2.5, handletextpad=0.1, borderpad=0.1, labelspacing=0.2)
    fig.tight_layout(pad=0.3, w_pad=0.6)
    fig.savefig(OUT / "scalability.pdf")
    print("wrote scalability.pdf")


if __name__ == "__main__":
    teaser(sys.argv[1] if len(sys.argv) > 1 else "al_telescopic_ota_with_bias")
    scalability()
