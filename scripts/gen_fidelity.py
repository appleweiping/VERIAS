"""E0 -- generator-level fidelity of the delivered drawings (WP-F; I5 §8.1; generalises r3/I5/fx_weave_fidelity.py).

Per circuit and method, from what the delivered file SHOWS (visible text) and stores:
  present        device found by name
  kind_ok        symbol polarity / kind equals the netlist kind (transistors)
  model_shown    the model name is visible on (or in the legend of) the device
  params_shown   every instance parameter k=v is visible
  values_shown   the value of passives / sources is visible
  ctrl_kept      the controlling element of F/H is named (visible or stored)
  ports_bound    declared (else inferred) port nets visible by name
  own_verdict    the method's own verifier (ANCHOR: the certificate where WP-C's verifier exists, else the round-2
                 gate; Weave: its compare(); ELK: none)
  netgen_l2      netgen LVS of the extracted drawing against the source (eda.spice_out.write_spice, WP-E; None until
                 then); silent_corruption = own_verdict passes and netgen fails
Methods: anchor (realize_intent under the active profile), weave_true / weave_safe (Weave modes), elk (layout).
Writes <out>.jsonl and <out>.txt. Usage:
  python scripts/gen_fidelity.py --sets align_main,user --methods anchor,weave_true,weave_safe,elk --out <prefix>
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

NETGEN_LVS = "/media/lenovo/data2/netlist2schematic/tools/netgen_lvs.sh"
SKIP = {"inst", "value", "ctrl"}
USER = {
    "user_divider": "* divider\nV1 vin 0 DC 5\nR1 vin vout 1k\nR2 vout 0 1Meg\n.end",
    "user_mos_cccs": ("* MOS + CCCS\nVdd vdd 0 1.8\nVs1 a 0 0\nVs2 b 0 0\nM1 out inp a 0 nch_lvt w=2u l=180n m=4\n"
                      "M2 out2 inn b 0 pch w=4u l=180n\nR1 vdd out 10k\nR2 vdd out2 10k\nF1 0 vout Vs1 2.5\nR3 vout 0 1k\n.end"),
}


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def toks(s):
    return set(re.split(r"[\s:=,()]+", norm(s))) | {norm(s)}


def port_nets(c):
    from n2s.netlist import is_ground, is_supply
    from n2s.recognize import classify_port
    if c.interface.ports:
        return [p.name for p in c.interface.ports if p.role in ("signal", "bias", "clock")]
    if c.ports:
        return [p for p in c.ports if not (is_ground(p) or is_supply(p))]
    return [n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk") and not (is_ground(n) or is_supply(n))]


def _val(d, k="value"):
    v = (d.params_raw or {}).get(k) or (d.params or {}).get(k)
    return getattr(v, "text", v) if v is not None else ""


def visible_counts(c, sch, legend_text=""):
    """Counts from the visible text of a Schematic (device label lines, legend) and its symbol kinds."""
    from n2s.extract import SYM_KIND
    lab, kind, attrs = {}, {}, {}
    for i in sch.insts.values():
        if i.role == "device":
            name = (i.dev or (i.label or "").split("\n")[0]).split(":")[0]
            lab[name] = toks(" ".join((i.label or "").split("\n")))
            kind[name] = SYM_KIND.get(i.sym.name, i.sym.name)
            attrs[name] = i.attrs or {}
    leg = toks(legend_text)
    out = Counter()
    for d in c.devices:
        out["n_dev"] += 1
        if d.name not in lab:
            continue
        out["present"] += 1
        t = lab[d.name] | leg
        if d.kind in ("nmos", "pmos", "npn", "pnp"):
            out["n_tr"] += 1
            out["kind_ok"] += kind.get(d.name) == d.kind
            m = getattr(d.model, "text", d.model) or ""
            out["model_shown"] += bool(m) and norm(m) in t
        elif _val(d):
            out["n_val"] += 1
            out["values_shown"] += norm(_val(d)) in t
        ex = [(k, getattr(v, "text", v)) for k, v in (d.params_raw or d.params or {}).items() if k not in SKIP]
        if ex:
            out["n_param_dev"] += 1
            out["params_shown"] += all(norm(k) in t and norm(v) in t for k, v in ex)
        if d.kind in ("cccs", "ccvs"):
            ctrl = _val(d, "ctrl") or (d.refs or {}).get("ctrl")
            out["n_ctrl"] += 1
            out["ctrl_kept"] += bool(ctrl) and (norm(ctrl) in t or norm(attrs[d.name].get("n2s_ref_ctrl")) == norm(ctrl))
    names = {norm(i.label.split("\n")[0]) for i in sch.insts.values()
             if i.role in ("port", "netlabel", "gnd", "vdd", "vneg", "body") and i.label}
    pn = port_nets(c)
    out["n_ports"] = len(pn)
    out["ports_bound"] = sum(1 for p in pn if norm(p) in names)
    return dict(out)


def netgen_l2(c, sch):
    """netgen LVS of the extracted drawing vs the source netlist; None until WP-E's write_spice exists."""
    try:
        from n2s.drawio import read_drawio, to_drawio
        from n2s.eda.spice_out import write_spice
        from n2s.extract import extract
        ext, _ = extract(read_drawio(to_drawio(sch)))
        a, b = write_spice(c), write_spice(ext)
    except NotImplementedError:
        return None
    except Exception as e:  # noqa: BLE001
        return f"error:{type(e).__name__}"
    with tempfile.TemporaryDirectory() as td:
        pa, pb = Path(td) / "a.spice", Path(td) / "b.spice"
        pa.write_text(a)
        pb.write_text(b)
        p = subprocess.run(["bash", NETGEN_LVS, str(pa), c.name, str(pb), ext.name, "", str(Path(td) / "rep")],
                           capture_output=True, text=True, timeout=900)
        return (p.stdout or "").strip().splitlines()[-1] if p.stdout else "ERROR"


def run_method(method, c):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    if method == "anchor":
        from n2s.agent import realize_intent
        from n2s.recognize import recognize
        sch, ev = realize_intent(c, recognize(c), {})
        try:
            from n2s.binding import verify_file
            own = bool(verify_file(c, to_drawio(sch)).sound)
        except NotImplementedError:
            own = bool(equivalent(c, extract(read_drawio(to_drawio(sch)))[0], "strict"))
        legend = " ".join(i.label for i in sch.insts.values() if i.role == "legend")
        return sch, own, legend
    if method in ("weave_true", "weave_safe"):
        from n2s.baselines import weave
        sch, info = weave.run(c, mode="true" if method == "weave_true" else "polarity_safe", show_values=True)
        return sch, bool(info.get("match")), ""
    if method == "elk":
        from n2s.baselines import elk
        sch = elk.layout(c, fair=True)
        return sch, None, ""
    raise ValueError(method)


def main():
    from n2s.netlist import parse_netlist
    from run_bench import load_set
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", default="align_main,user")
    ap.add_argument("--methods", default="anchor,weave_true,weave_safe,elk")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    items = []
    for s in a.sets.split(","):
        if s == "user":
            items += [("user", {"id": k, "circuit": parse_netlist(v, k)}) for k, v in USER.items()]
        else:
            items += [(s, it) for it in load_set(s, 0, 0)]
    if a.ids:
        keep = set(a.ids.split(","))
        items = [(s, it) for s, it in items if it["id"] in keep]
    rows = []
    agg = {m: Counter() for m in a.methods.split(",")}
    for s, it in items:
        c = it["circuit"]
        for m in a.methods.split(","):
            r = {"set": s, "id": it["id"], "method": m}
            try:
                sch, own, legend = run_method(m, c)
                r.update(visible_counts(c, sch, legend))
                r["own_verdict"] = own
                ng = netgen_l2(c, sch)
                r["netgen_l2"] = ng
                r["silent_corruption"] = (bool(own) and ng not in (None, "MATCH")) if ng is not None else None
                agg[m].update({k: v for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool)})
                agg[m]["circuits"] += 1
                agg[m]["own_pass"] += bool(own)
            except Exception as e:  # noqa: BLE001
                r["error"] = repr(e)[:300]
                r["trace"] = traceback.format_exc()[-500:]
            rows.append(r)
            print(json.dumps(r)[:300], flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    lines = []
    for m, g in agg.items():
        lines.append(f"{m:<11} circuits {g['circuits']} own_pass {g['own_pass']}  kind_ok {g['kind_ok']}/{g['n_tr']}  "
                     f"model {g['model_shown']}/{g['n_tr']}  params {g['params_shown']}/{g['n_param_dev']}  "
                     f"values {g['values_shown']}/{g['n_val']}  ctrl {g['ctrl_kept']}/{g['n_ctrl']}  "
                     f"ports {g['ports_bound']}/{g['n_ports']}")
    out.with_suffix(".txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
