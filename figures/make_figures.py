"""Paper figures (round 2; run on the server from the dev dir):
  teaser panels  -- exported by draw.io itself from the emitted .drawio files (what a user would open), cropped PDF
  scalability.pdf -- crossings and wall time vs. device count (AG dev + ALIGN), per method, with log-log fits

  FINAL=agent_roles python figures/make_figures.py [teaser_circuit_id]
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 7.5,
                     "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7})
RUNS = Path("../runs")
OUT = Path("../runs/figures_v2")
OUT.mkdir(parents=True, exist_ok=True)
FINAL = os.environ.get("FINAL", "agent_roles")
COL = {FINAL: "#D9822B", "rules_bon": "#3C9A57", "weave": "#4A72C4", "elk": "#8A8A8A"}
MARK = {FINAL: "o", "rules_bon": "s", "weave": "^", "elk": "x"}
LBL = {FINAL: "ANCHOR", "rules_bon": "Rules-BoN", "weave": "Weave", "elk": "ELK"}


def load(run):
    p = RUNS / run / "results_rescored.jsonl"
    if not p.exists():
        p = RUNS / run / "results.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def teaser(cid, run="A3_align"):
    """Export the emitted .drawio files of one design with draw.io (cropped PDF), one per method."""
    tmp = OUT / f"teaser_src_{cid}"
    tmp.mkdir(exist_ok=True)
    for m, tag in (("weave", "weave"), ("elk", "elk"), (FINAL, "claude-sonnet-5"), ("rules_bon", "rules_bon")):
        f = RUNS / run / "artifacts" / f"{cid}__{m}__{tag}.drawio"
        if f.exists():
            shutil.copy(f, tmp / f"{m}.drawio")
    (OUT / f"teaser_{cid}").mkdir(exist_ok=True)
    subprocess.run(["bash", "scripts/drawio_export.sh", str(tmp), str(OUT / f"teaser_{cid}"), "pdf"], check=False)
    rows = {r["method"]: r for r in load(run) if r["id"] == cid and r.get("model") in ("-", "claude-sonnet-5")}
    for m, r in rows.items():
        print(cid, m, "x", r.get("crossings"), "bends", r.get("bends"), "Lw", r.get("label_wire_syms"), "exact", r.get("exact_strict"))


def scalability():
    rows = load("A3_dev") + load("A3_devxl") + load("A3_devxl_final") + load("A3_align")
    timing = load("T3_time")            # isolated: one job at a time, no PNG
    fig, ax = plt.subplots(1, 2, figsize=(3.45, 1.75))
    for m in ("weave", "elk", "rules_bon", FINAL):
        pts = sorted((r["n_dev"], r["crossings"]) for r in rows
                     if r["method"] == m and r.get("exact_nobulk") and "error" not in r and r.get("model") in ("-", "claude-sonnet-5"))
        tp = sorted((r["n_dev"], (r.get("wall") or 0) - (r.get("llm_latency_live") or 0) + (r.get("llm_latency") or 0))
                    for r in timing if r["method"] == m and "error" not in r)
        if not pts:
            continue
        x = np.array([p[0] for p in pts], float)
        ax[0].scatter(x, [p[1] + 1 for p in pts], s=5, alpha=0.6, lw=0.5 if MARK[m] == "x" else 0, marker=MARK[m], color=COL[m], label=LBL[m])
        if tp:
            ax[1].scatter([p[0] for p in tp], [max(p[1], 0.05) for p in tp], s=6, alpha=0.7, lw=0.5 if MARK[m] == "x" else 0,
                          marker=MARK[m], color=COL[m])
        sel = x >= 5
        if sel.sum() > 5:
            b, a = np.polyfit(np.log(x[sel]), np.log(np.array([p[1] + 1 for p in pts])[sel]), 1)
            xs = np.linspace(x[sel].min(), x[sel].max(), 20)
            ax[0].plot(xs, np.exp(a) * xs ** b, color=COL[m], lw=0.8)
            print(m, "crossing slope", round(b, 2))
    from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter
    for a, yl in zip(ax, ("crossings + 1", "time (s), isolated")):
        a.set_xscale("log")
        a.set_yscale("log")
        a.set_xlabel("devices")
        a.set_ylabel(yl)
        a.grid(alpha=0.3, which="both", lw=0.3)
    ax[1].xaxis.set_major_locator(FixedLocator([3, 10, 30]))
    ax[1].xaxis.set_major_formatter(ScalarFormatter())
    ax[1].xaxis.set_minor_formatter(NullFormatter())
    ax[0].legend(frameon=False, markerscale=1.8, handletextpad=0.2, borderpad=0.1, labelspacing=0.2, loc="upper left")
    fig.tight_layout(pad=0.3, w_pad=0.6)
    fig.savefig(OUT / "scalability.pdf")
    print("wrote", OUT / "scalability.pdf")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        teaser(sys.argv[1])
    scalability()
