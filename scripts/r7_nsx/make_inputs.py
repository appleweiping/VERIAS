"""Round 7 (NSX generality test), step 4: C-raw generation inputs of netlisted P0 cells.

For every cell the NSX item is built exactly as the framework's own loader builds it (`n2s.datasets._nsx_item`: the
stage-2 xschem simulation-mode netlist -> `n2s.pdk.to_primitive_spice` -> `load_spice_top`, declared ports from the
xschem `*.ipin/*.opin/*.iopin` comments), with `n2s.datasets.NSX_DIR` pointed at this machine's mirror
(<nsx>/n2s_data/{stage1 -> tree, netlists -> netlists}); the opaque id `nsd<k>` uses the same k as `nsx_dev()`.
The pre-registered C-raw condition is then applied: `n2s.datasets.make_condition(item, 'raw', seed=0)` (top cell
`top`, device lines shuffled, auto-numbered instance names renumbered within their letter class, no title, no
comments, no paths; declared port directions kept as structured ports).

The C-raw circuit is written as <nsx>/inputs/<id>.sp in the form the generation scripts read
(scripts/run_align_deepseek.py load_item -> n2s.netlist.parse_top, strict front end, profile r3):

    * top
    *n2s:version 1                       (+ '*n2s:map' pragmas only if a name needs escaping)
    *.ipin / *.opin / *.iopin <port>     (declared directions; the strict reader keeps them, xschem convention)
    .global ... / .model <m> nmos|pmos   (the converter's polarity cards, the IR's cards)
    .subckt top <ports in declared order>
    <device lines, C-raw order, written by n2s.eda.spice_out.device_tokens>
    .ends top
    .end

A real `.subckt` wrapper is used (not write_spice's `**.subckt` comment) because the independent checks read the
deck's top cell from it (scripts/r6_ngspice_check.py side A, scripts/r4_native_lvs.py). Supplies and grounds are not
declared: as for every other input, the framework types rails by name (n2s.netlist rail_kind: node 0, vdd*/vss*/gnd*
patterns, .global) and the `r5` arm adds topology supplies (n2s.intent.topology_supplies).

<id>.rename.json maps every C-raw device name to the designer's instance name in the .sch (C-raw -> converted ->
xschem drawing name) and every designer net to the framework's net (C-raw keeps net names, but the strict front end
folds case and maps the SPICE ground alias `gnd` to node `0`; the map is derived pin by pin), declared ports, the
converter report,
provenance, hashes and a round-trip check: load_item(<id>.sp) must give the same devices (name, kind, pins, model,
parameter texts), ports (order, direction) and rail kinds as the C-raw circuit.

`--diag-passive-cards` (DIAGNOSTIC, not the frozen path): a cell that the frozen loader rejects because the converter
writes PDK resistors / capacitors as `R`/`C` lines whose model word has no `.model` card (strict front end: "'cap_cmim'
is neither a value, a defined parameter nor a defined .model") is retried with `n2s.pdk.to_primitive_spice` wrapped
at run time to add `.model <m> r|c` cards for those models (as it already does for MOS). Such inputs are flagged
`diagnostic_workaround` in <id>.rename.json and INPUTS.json; nothing under src/ is changed.

usage: python scripts/r7_nsx/make_inputs.py --ids c_x,c_y [--nsx /tmp/claude-0/r7/nsx] [--diag-passive-cards]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT / "src", ROOT, ROOT / "scripts", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import r7common as R  # noqa: E402


def _txt(v) -> str:
    if v is None:
        return ""
    t = getattr(v, "text", None)
    return str(t) if t is not None and not isinstance(v, str) else str(v)


def deck_text(c, ports) -> str:
    from n2s.eda import names as N
    from n2s.eda.spice_out import _card_lines, device_tokens
    nm = N.build_map(c, "spice")
    lines = ["* top", f"{N.VERSION_PRAGMA} {N.PRAGMA_VERSION}"] + N.map_pragmas(nm)
    for p in ports:
        directive = {"in": "ipin", "out": "opin", "inout": "iopin"}.get(p.direction)
        if directive:
            lines.append(f"*.{directive} {nm.net.get(p.name, p.name)}")
    lines += _card_lines(c, nm, "spice")
    lines.append(".subckt top " + " ".join(nm.net.get(p.name, p.name) for p in ports))
    for d in c.devices:
        lines.append(" ".join(t for t in device_tokens(d, nm, "spice") if t != ""))
    lines += [".ends top", ".end"]
    return "\n".join(lines) + "\n"


def signature(c) -> dict:
    """Serialized circuit contract: effective leaf values, identities, ports and rails.

    The writer specializes bound child-scope expressions. Their original text
    and scope remain on the source IR; comparing that text with the emitted
    literal would reject a correct hierarchical parameter round-trip.
    """
    from n2s.semantics import effective_params
    devs = {}
    for d in c.devices:
        params = {}
        for k, v in effective_params(d).items():
            if k.lower() in ("inst",):
                continue
            params[k.lower()] = _txt(v).replace(" ", "")
        devs[d.name] = {"kind": d.kind, "pins": dict(d.pins), "model": _txt(d.model).strip(), "params": params}
    iface = c.interface
    ports = [(p.name, p.direction) for p in (iface.ports if iface else [])]
    rails = {n: r.kind for n, r in ((iface.rails if iface else {}) or {}).items()}
    return {"devices": devs, "ports": ports, "rails": rails, "globals": sorted(c.globals or [])}


def diff_sig(a: dict, b: dict) -> list:
    out = []
    for n in sorted(set(a["devices"]) | set(b["devices"])):
        x, y = a["devices"].get(n), b["devices"].get(n)
        if x is None or y is None:
            out.append(f"device {n} only in {'re-read deck' if x is None else 'C-raw circuit'}")
            continue
        for k in ("kind", "pins", "model"):
            if x[k] != y[k]:
                out.append(f"{n}.{k}: {x[k]} vs {y[k]}")
        for k in sorted(set(x["params"]) | set(y["params"])):
            if x["params"].get(k) != y["params"].get(k):
                out.append(f"{n}.{k}: {x['params'].get(k)} vs {y['params'].get(k)}")
    if a["ports"] != b["ports"]:
        out.append(f"ports {a['ports']} vs {b['ports']}")
    if a["rails"] != b["rails"]:
        out.append(f"rails {a['rails']} vs {b['rails']}")
    if a["globals"] != b["globals"]:
        out.append(f"globals {a['globals']} vs {b['globals']}")
    return out


def passive_cards_wrapper(orig):
    """DIAGNOSTIC wrapper of n2s.pdk.to_primitive_spice: `.model <m> r|c` cards for converted R/C lines whose model
    word has none (the converter writes cards only for MOS/BJT polarity)."""
    def wrapped(text, pdk=None):
        conv, rep = orig(text, pdk)
        lines = conv.split("\n")
        have = {ln.split()[1].lower() for ln in lines if ln.lower().startswith(".model ") and len(ln.split()) > 2}
        cards = []
        for ln in lines:
            t = ln.split()
            if len(t) > 3 and t[0][:1].upper() in "RC" and "=" not in t[3] and t[3].lower() not in have:
                have.add(t[3].lower())
                cards.append(f".model {t[3]} {t[0][:1].lower()}")
        if cards:
            i = 0
            while i < len(lines) and lines[i].lstrip().startswith("*"):
                i += 1
            conv = "\n".join(lines[:i] + cards + lines[i:])
            rep = dict(rep, diag_passive_cards=cards)
        return conv, rep
    return wrapped


def net_map(back_c, dev: dict, sim_text: str, pdk: str, ports_designer: list) -> dict:
    """{designer net -> framework net} through the device pins (C-raw device -> designer device, role by role) and the
    declared ports; conflicts are listed (a designer net seen as two framework nets or the reverse). Two designer
    nets that are both SPICE ground aliases (gnd / GND / 0: distinct nets for xschem, which is case-sensitive, one node
    for ngspice) merging into node 0 are not a conflict: they are listed under `spice_ground_merge`."""
    from n2s.eda.xschem_read import parse_netlist_top
    nd = {v["drawing_name"]: v for v in parse_netlist_top(sim_text, pdk).values()}
    fwd, bwd, issues, merged = {}, {}, [], set()

    def bind(a, b, why):
        if fwd.setdefault(a, b) != b:
            issues.append(f"{why}: designer {a} -> {b} conflicts with {a}->{fwd.get(a)} / {bwd.get(b)}<-{b}")
            return
        prev = bwd.setdefault(b, a)
        if prev != a:
            # round 7 (generality): the framework keeps a declared ground port's name (gnd), not only node 0
            if b.lower() in ("0", "gnd") and {prev.lower(), a.lower()} <= {"gnd", "0"}:
                merged.update((prev, a))
            else:
                issues.append(f"{why}: designer {a} -> {b} conflicts with {a}->{fwd.get(a)} / {bwd.get(b)}<-{b}")
    flat = None
    for d in back_c.devices:
        dn = dev.get(d.name, d.name)
        if "/" in dn:                # round 7 (hierarchical cells): a device inside a sub-cell instance, bound by
            if flat is None:         # position through the flattened designer netlist (check_craw's own reader)
                import check_craw as K
                flat = K.parse(sim_text)["devices"]
                inst = K.designer_instance
            k = inst(flat, dn)
            if k is None:
                issues.append(f"{d.name}: designer device {dn} not in the flattened xschem netlist")
                continue
            for n0, net in zip(flat[k]["pins"], d.pins.values()):
                bind(n0, net, f"{d.name}")
            continue
        x = nd.get(dn)
        if x is None:
            issues.append(f"{d.name}: designer device {dn} not in the xschem netlist")
            continue
        for role, net in d.pins.items():
            if role in x["pins"]:
                bind(x["pins"][role], net, f"{d.name}.{role}")
    fports = [p.name for p in back_c.interface.ports]
    for pd_, pf in zip(ports_designer, fports):
        bind(pd_, pf, f"port {pd_}")
    return {"map": fwd, "issues": issues, "spice_ground_merge": sorted(merged)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--diag-passive-cards", action="store_true",
                    help="DIAGNOSTIC: retry loader rejections with .model cards for converted PDK passives")
    a = ap.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        print("note: PYTHONHASHSEED is not 0 (source /tmp/claude-0/env.sh)", file=sys.stderr)
    ids = R.parse_ids(a.ids)
    cells = R.require_p0(ids)
    nsx = Path(a.nsx)
    data = nsx / "n2s_data"
    data.mkdir(parents=True, exist_ok=True)
    for name, target in (("stage1", nsx / "tree"), ("netlists", nsx / "netlists")):
        link = data / name
        if not link.exists():
            link.symlink_to(target)
    import n2s.datasets as D
    from run_align_deepseek import load_item
    D.NSX_DIR = data                       # the loader's own paths, on this machine's mirror
    order = {c["id"]: k for k, c in enumerate(sorted(R.load_json(R.P0_LIST)["cells"], key=lambda c: c["id"]), 1)}
    # round 7 (generality test, after the draw): a sampled cell is numbered as the registered NSX-v1 loader numbers
    # it (n2s.datasets.nsx_v1: pool 'v1', opaque id nsx<k>, k = its position in the manifest). The C-raw input does not
    # depend on it (make_condition seeds by the cell id); only the opaque id recorded in rename.json does
    man = R.sample_manifest()
    sorder = {c["id"]: k for k, c in enumerate((man or {}).get("sample", []), 1)}

    def nsx_item(cell, cid):
        if cid in sorder:
            return D._nsx_item(cell, sorder[cid], "v1", "nsx", True)
        return D._nsx_item(cell, order[cid], "P0", "nsd", D._r3_default())
    out = nsx / "inputs"
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    for cid in ids:
        cell = cells[cid]
        item, rej = nsx_item(cell, cid)
        diag = None
        if item is None:
            print(f"{cid}: REJECTED by the NSX loader (frozen path): {rej['reason'][:300]}")
            if not a.diag_passive_cards:
                summary.append({"id": cid, "ok": False, "reject": rej})
                continue
            import n2s.pdk as P
            orig = P.to_primitive_spice
            P.to_primitive_spice = passive_cards_wrapper(orig)
            try:
                item, rej2 = nsx_item(cell, cid)
            finally:
                P.to_primitive_spice = orig
            if item is None:
                print(f"{cid}: still rejected with the diagnostic passive cards: {rej2}")
                summary.append({"id": cid, "ok": False, "reject": rej, "diag_reject": rej2})
                continue
            diag = {"workaround": "passive .model cards (to_primitive_spice wrapped at run time)",
                    "frozen_path_reject": rej["reason"], "cards": item["convert_report"].get("diag_passive_cards")}
            print(f"{cid}: DIAGNOSTIC input with {diag['cards']}")
        if not item.get("ingest_ok"):
            # round 7 (generality test): the frozen loader's own verdict (unknown device models, unresolved sub-cells,
            # no devices) is an ingest failure of the cell: no deck is written, the framework never sees a black box
            why = {"unknown_models": item["convert_report"].get("unknown_models"),
                   "unresolved_cells": item.get("unresolved_cells"),
                   "pin_count_errors": item["convert_report"].get("pin_count_errors")}
            print(f"{cid}: INGEST FAILED (frozen loader: ingest_ok=False) {why}")
            summary.append({"id": cid, "ok": False, "ingest_ok": False, "reject": why})
            continue
        try:
            rec, line, srec = one_cell(a, out, cid, cell, item, diag)
        except Exception as e:  # noqa: BLE001 - one cell's failure is that cell's ingest failure (intention to treat)
            (out / f"{cid}.sp").unlink(missing_ok=True)
            print(f"{cid}: INGEST FAILED ({type(e).__name__}: {str(e)[:300]})")
            summary.append({"id": cid, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"})
            continue
        (out / f"{cid}.rename.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        summary.append(srec)
        print(line, flush=True)
    (out / "INPUTS.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


def one_cell(a, out, cid, cell, item, diag):
    """The C-raw deck of one ingested cell, its rename map and round-trip check."""
    import n2s.datasets as D
    from run_align_deepseek import load_item
    if True:
        cr = D.make_condition(item, "raw", seed=a.seed)
        c = cr["circuit"]
        ports = list(cr["top_ports"])
        text = deck_text(c, ports)
        deck = out / f"{cid}.sp"
        deck.write_text(text, encoding="utf-8", newline="\n")
        # C-raw name -> converted name (make_condition) -> designer's .sch instance name (converter name_map)
        conv_of = cr["dev_name_map"]
        draw_of = item["dev_name_map"]
        leaf_of = (item.get("convert_report") or {}).get("name_map") or {}

        def designer_name(conv):
            # round 7 (hierarchical cells): a flattened device 'x1/M5_' is the sub-cell instance path + the converted
            # leaf, whose drawing name is in the converter's own name map (its dedup suffix: 'M5_' -> 'M5')
            if "/" in conv and draw_of.get(conv, conv) == conv:
                path, _, leaf = conv.rpartition("/")
                return f"{path}/{leaf_of.get(leaf, leaf)}"
            return draw_of.get(conv, conv)
        dev = {n: designer_name(conv_of.get(n, n)) for n in (d.name for d in c.devices)}
        back = load_item(deck)
        rt = diff_sig(signature(c), signature(back["circuit"]))
        sim_text = Path(item["sim_path"]).read_text(encoding="utf-8", errors="replace")
        nmap = net_map(back["circuit"], dev, sim_text, cell["pdk"], [p.name for p in D.spice_ports(sim_text)])
        rec = {"id": cid, "condition": "raw", "seed": a.seed, "opaque_id": item.get("opaque_id"),
               "pdk": cell["pdk"], "tier": cell["tier"], "path": cell["path"], "repo": cell["repo"],
               "sha": cell["sha"], "license": cell.get("license"),
               "dev": dev, "dev_converted": {n: conv_of.get(n, n) for n in dev},
               "net": nmap["map"], "net_map_issues": nmap["issues"],
               "spice_ground_merge": nmap["spice_ground_merge"],
               "diagnostic_workaround": diag,
               "ports": [{"name": p.name, "direction": p.direction, "role": p.role} for p in ports],
               "rails_seen_by_framework": {n: r.kind for n, r in (back["circuit"].interface.rails or {}).items()},
               "ingest_ok": item.get("ingest_ok"), "unresolved_cells": item.get("unresolved_cells"),
               "convert_report": {k: v for k, v in item["convert_report"].items() if k != "name_map"},
               "sim_netlist": item["sim_path"], "sim_sha256": R.sha256_file(item["sim_path"]),
               "sch": item["sch_path"], "sym_dirs": item["sym_dirs"],
               "deck": str(deck), "deck_sha256": hashlib.sha256(text.encode()).hexdigest(),
               "n_devices": len(c.devices), "roundtrip_issues": rt, "roundtrip_ok": not rt}
        srec = {"id": cid, "ok": not rt, "diagnostic_workaround": bool(diag), "n_devices": len(c.devices),
                "ports": [p.name for p in ports], "roundtrip_issues": rt,
                "ingest_ok": item.get("ingest_ok"), "extra_pins": item["convert_report"].get("extra_pins")}
        line = (f"{cid} ({cell['pdk']}, {cell['tier']}, {len(c.devices)} devices, ports {[p.name for p in ports]}): "
                f"ingest_ok={item.get('ingest_ok')} round-trip {'ok' if not rt else 'ISSUES ' + str(rt[:4])}; "
                f"rails seen {rec['rails_seen_by_framework']}")
        return rec, line, srec


if __name__ == "__main__":
    main()
