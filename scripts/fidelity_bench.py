"""Generator-level fidelity: do generators silently change the design? (WP-V; I5 §8.1 E0, ROUND3_PLAN V4.)

Per circuit x method artifact (draw.io drawing, or a Weave .asc through baselines.weave.asc_to_schematic) against the
TRUE source netlist:
  devices_present    reference devices found by instance name in the drawing (fraction)
  polarity_ok        name-matched devices with the reference kind (nmos/pmos, npn/pnp) (fraction)
  model_shown        reference model names visible in the drawing's text (fraction of devices with a model)
  params_shown       instance parameters (w, l, m, nf, ...) whose value is visible next to the device (fraction)
  values_shown       R/C/L/source values visible (fraction)
  ctrl_kept          F/H controlling-source references kept (fraction)
  ports_bound        reference port names drawn on the right net (name-anchored read of the extracted netlist)
  netgen_l2          netgen on the source vs the extracted netlist with properties and pins (MATCH)
  own_verdict        the method's own reported check (results.jsonl exact_strict, or Weave's MATCH line)
  silent_corruption  own_verdict ∧ ¬netgen_l2
Value / parameter visibility is a text search of the visible labels (HTML stripped) for the source spelling or an
equivalent SPICE number; the I1 display contract (display.check_visible, WP-B) replaces it when implemented.

  python scripts/fidelity_bench.py --pairs pairs.jsonl --out v4.jsonl
  pairs.jsonl: {"id", "method", "netlist" | "netlist_text", "artifact", "own_verdict": true|false|null, "ports": [...]}
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

SIZE_KEYS = ("w", "l", "m", "nf", "nfin", "mult", "area")


def visible_text(sch) -> dict:
    """{device name (lower): visible text near it}: the device cell's own label (HTML stripped)."""
    out = {}
    for i in sch.insts.values():
        if i.role == "device":
            lab = re.sub(r"<[^>]+>", " ", html.unescape(i.label or ""))
            first = ((i.dev or lab or i.id or "").split() or [""])[0]
            out[first.split(":")[0].lower()] = lab
    return out


def _shown(value, text: str) -> bool:
    from oracles.ngspice_dump import spice_number
    v = str(value).strip()
    if not v:
        return True
    if re.search(re.escape(v), text, re.I):
        return True
    num = spice_number(v)
    if num is None:
        return False
    for tok in re.findall(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?[a-zA-Z]*", text):
        x = spice_number(tok)
        if x is not None and num and abs(x - num) <= 1e-9 * abs(num):
            return True
    return False


def fidelity(ref, sch, own_verdict=None, ports=None) -> dict:
    from n2s.evals import score_readback
    from n2s.extract import extract
    from oracles import netgen_lvs as NL
    ext = extract(sch)[0]
    by_ext = {d.name.lower(): d for d in ext.devices}
    vis = visible_text(sch)
    rec = defaultdict(float)
    n = len(ref.devices) or 1
    present = [d for d in ref.devices if d.name.lower() in by_ext]
    rec["devices_present"] = len(present) / n
    pol = [d for d in present if d.kind in ("nmos", "pmos", "npn", "pnp")]
    rec["polarity_ok"] = (sum(by_ext[d.name.lower()].kind == d.kind for d in pol) / len(pol)) if pol else None
    with_model = [d for d in ref.devices if d.model and d.kind in ("nmos", "pmos", "npn", "pnp", "diode", "subckt")
                  and d.model.lower() not in ("nmos", "pmos", "npn", "pnp", "d")]
    rec["model_shown"] = (sum(_shown(d.model, vis.get(d.name.lower(), "")) for d in with_model) / len(with_model)) \
        if with_model else None
    params = [(d, k, v) for d in ref.devices for k, v in (getattr(d, "params_raw", None) or d.params).items()
              if k.lower() in SIZE_KEYS]
    rec["params_shown"] = (sum(_shown(v, vis.get(d.name.lower(), "")) for d, k, v in params) / len(params)) \
        if params else None
    vals = [(d, d.params["value"]) for d in ref.devices if d.kind in ("res", "cap", "ind", "vsrc", "isrc")
            and d.params.get("value")]
    rec["values_shown"] = (sum(_shown(v, vis.get(d.name.lower(), "")) for d, v in vals) / len(vals)) if vals else None
    ctrl = [d for d in ref.devices if d.kind in ("cccs", "ccvs")]
    rec["ctrl_kept"] = (sum(str(by_ext.get(d.name.lower()).params.get("ctrl", "")).lower() ==
                            str(d.params.get("ctrl", "")).lower() for d in ctrl if d.name.lower() in by_ext) / len(ctrl)) \
        if ctrl else None
    if ports is not None:
        ref.ports = list(ports)
    s = score_readback(ref, ext, drawing=sch)
    req = [r for r in s["nets"] if r["net"] in (ref.ports or [])]
    rec["ports_bound"] = (sum(r["correct"] and r["name_ok"] for r in req) / len(req)) if req else None
    lv = NL.lvs_circuits(ref, ext, "top", ports=ref.ports, level="bound")
    rec["netgen_verdict"] = lv["verdict"]
    rec["netgen_l2"] = None if lv["verdict"] == "UNAVAILABLE" else lv["verdict"] == "MATCH"
    rec["own_verdict"] = own_verdict
    rec["silent_corruption"] = (bool(own_verdict) and rec["netgen_l2"] is False) if own_verdict is not None and \
        rec["netgen_l2"] is not None else None
    return dict(rec)


def load_artifact(path: str, ref):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".asc":
        from n2s.baselines.weave import postprocess
        return postprocess(ref, text)[0]
    from n2s.drawio import read_drawio
    return read_drawio(text)


def main(argv=None):
    from n2s.netlist import parse_netlist
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = []
    with open(a.out, "w") as fh:
        for line in Path(a.pairs).read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            ref = parse_netlist(rec.get("netlist_text") or Path(rec["netlist"]).read_text(), name=rec.get("id", "ref"))
            try:
                row = fidelity(ref, load_artifact(rec["artifact"], ref), rec.get("own_verdict"), rec.get("ports"))
            except Exception as e:  # noqa: BLE001 -- recorded, never dropped
                row = {"error": repr(e)[:300]}
            row.update(id=rec.get("id"), method=rec.get("method"))
            rows.append(row)
            fh.write(json.dumps(row) + "\n")
    by = defaultdict(list)
    for r in rows:
        by[r.get("method")].append(r)
    for m, rs in sorted(by.items(), key=lambda kv: str(kv[0])):
        def mean(k):
            v = [r[k] for r in rs if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)]
            return f"{sum(v) / len(v):.3f}" if v else "n/a"
        sc = [r["silent_corruption"] for r in rs if r.get("silent_corruption") is not None]
        print(f"{m}: n={len(rs)} devices {mean('devices_present')} polarity {mean('polarity_ok')} model "
              f"{mean('model_shown')} params {mean('params_shown')} values {mean('values_shown')} ports "
              f"{mean('ports_bound')} netgen_l2 {sum(1 for r in rs if r.get('netgen_l2'))}/{len(rs)} "
              f"silent corruption {sum(sc)}/{len(sc)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
