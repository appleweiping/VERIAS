"""Design-level driver (round 6): flat decks go straight to the loop; hierarchical decks keep their hierarchy.

    run_design(deck, out, arm, client) -> record

Hierarchical deck (X instances of .subckt definitions):
  * cells in children-first order: every definition reachable from the top, then the top;
  * each cell is drawn by the SAME loop and arm as a flat circuit (its own plan / review / checks), from the
    hierarchy view of that cell (n2s.design_hierarchy): its subcircuit instances are devices of kind 'subckt';
  * a child's symbol (n2s.engineer.cells: amplifier triangle, inverter, box) is registered before its parents are
    drawn; all cells share one xschem directory, so xschem netlists the design hierarchically;
  * every cell is checked against the source flattened from that cell (same parser on both sides) and by Netgen.
The design record lists the cells, their selected versions and the top cell's check (the whole design).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path


def cells_of(deck_text: str, name: str):
    """(design, [cell names children-first], {cell: instance path used for its view}) or (None, [], {}) if flat."""
    from ..design_hierarchy import parse_design
    try:
        D = parse_design(deck_text, name)
    except Exception:  # noqa: BLE001 - e.g. undefined macros: drawn flat, the macros as black-box symbols
        return None, [], {}
    st = D.stats()
    if not st.get("instance_count"):
        return None, [], {}
    order, first = [], {}

    def visit(inst):
        for ch in inst.children:
            visit(D.instances[ch] if not hasattr(ch, "children") else ch)
        if inst.cell not in first:
            first[inst.cell] = inst.path
            order.append(inst.cell)
    root = D.root if hasattr(D, "root") else None
    if root is None:
        raise RuntimeError("hierarchical design without a root instance")
    visit(root)
    return D, order, first


def _load_cell(path, cell):
    """The source flattened from one definition (explicit top), like run_align_deepseek.load_item."""
    from ..netlist import parse_top
    text = Path(path).read_text(encoding="utf-8")
    return parse_top(text, cell, top=cell, profile="r3", title=False, file=str(path), base_dir=Path(path).parent,
                     allow_blackbox=True)


def cell_view(D, first, text: str, cell: str):
    """The circuit a cell is drawn from: the hierarchy view of that cell (its subcircuit instances are devices of kind
    'subckt'), with the cell's own source tokens and interface spelling."""
    from .loader import _keep_bare_models, keep_port_spelling
    view = D.view(first[cell]).circuit
    view.name = cell
    # round 6b (certificate false alarm, cdb_wl top cell: cards_ok False at every pitch): definitions of cells that
    # are drawn as their own cells (grandchildren included) are drawn, not cards of this cell
    drawn_cells = {str(k).lower() for k in first}
    for name, sd in (getattr(view, "subckts", None) or {}).items():
        if str(name).lower() in drawn_cells:
            sd.drawn = True
    _keep_bare_models(view, text, cell=cell)        # the cell's own source tokens ('nmos4', 'capacitor')
    keep_port_spelling(view, text, cell=cell)       # its interface as written ('gnd', not the canonical '0')
    return view


def cell_views(deck) -> list:
    """[(cell, is_top, view circuit)] of a hierarchical deck in drawing order (children first); [] for a flat deck."""
    text = Path(deck).read_text(encoding="utf-8", errors="replace")
    D, order, first = cells_of(text, Path(deck).stem)
    if D is None:
        return []
    return [(cell, cell == order[-1], cell_view(D, first, text, cell)) for cell in order]


def prepare_cell(D, first, text: str, deck: Path, out: Path, cell: str, is_top: bool, cid: str | None = None,
                 seed: int = 0) -> dict:
    """Everything one cell of a hierarchical deck is drawn and checked with (shared by the fixed loop, the agent
    drivers and the interactive command line): its view circuit, its own deck copy, the flattened reference, the
    engine. Raises if the source cell cannot be flattened."""
    from .engine import Engine
    from .loader import keep_port_spelling, load_deck as load_item
    view = cell_view(D, first, text, cell)
    cdir = out / "cells" / cell
    cdir.mkdir(parents=True, exist_ok=True)
    cdeck = cdir / f"{cell}.sp"                      # the source deck, top = this cell (load_item picks it)
    if not cdeck.exists() or cdeck.read_text(encoding="utf-8") != text:
        cdeck.write_text(text, encoding="utf-8")
    c_ref = deck if is_top else cdeck
    flat = load_item(c_ref)["circuit"] if is_top else _load_cell(cdeck, cell)
    if not is_top:                                   # the reference keeps the cell's interface as written
        keep_port_spelling(flat, text, cell=cell)
    item = {"id": cell if not is_top else (cid or deck.stem), "circuit": view, "path": str(c_ref)}
    eng = Engine(c_ref, item["id"], seed=seed, item=item)
    return {"cell": cell, "is_top": is_top, "view": view, "dir": cdir, "deck": c_ref, "flat": flat, "engine": eng,
            "cid": item["id"], "workdir": out / "work"}


def register_cell(cell: str, view):
    """After a cell is delivered: its symbol (amplifier, inverter, box), interface spelling and text side are
    registered, so its parents draw it as one instance."""
    from ..realize import CELL_NAMES_SIDE, CELL_SYMBOLS
    from ..xs.house import CELL_PORT_SPELLING
    from .cells import cell_symbol
    ports = [p.name for p in (view.interface.ports if getattr(view, "interface", None) else [])] or list(view.ports)
    CELL_SYMBOLS[cell] = cell_symbol(cell, ports, view)
    CELL_PORT_SPELLING[cell] = dict(getattr(view, "port_spelling", None) or {})
    CELL_NAMES_SIDE.add(CELL_SYMBOLS[cell].name)


def run_design(deck, out_dir, arm, client=None, cid: str | None = None, seed: int = 0, log=print,
               cell_runner=None) -> dict:
    """Draw a deck: flat -> one run; hierarchical -> every cell children-first, then the design record. `cell_runner`
    (round 6b) draws one cell: (cell dict from prepare_cell, arm, client, log) -> record; default the fixed loop
    (n2s.engineer.loop.run); the agent drivers pass their own (n2s.engineer.agent)."""
    from .loop import run
    deck = Path(deck)
    out = Path(out_dir)
    text = deck.read_text(encoding="utf-8", errors="replace")
    D, order, first = cells_of(text, deck.stem)

    def default_runner(cd, arm, client, log):
        return run(cd["deck"], cd["dir"], arm, client=client, cid=cd["cid"], seed=seed, log=log, engine=cd["engine"],
                   workdir=cd["workdir"], c_ref=cd["flat"], cell=cd["cell"])
    runner = cell_runner or default_runner
    if D is None:
        if cell_runner is None:
            return run(deck, out, arm, client=client, cid=cid, seed=seed, log=log)
        from .engine import Engine
        eng = Engine(deck, cid, seed=seed)
        return runner({"cell": None, "is_top": True, "view": eng.c, "dir": out, "deck": deck, "flat": None,
                       "engine": eng, "cid": cid or eng.cid, "workdir": None}, arm, client, log)
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    recs = {}
    top_cell = order[-1]
    for cell in order:
        try:
            cd = prepare_cell(D, first, text, deck, out, cell, cell == top_cell, cid=cid, seed=seed)
        except Exception as e:  # noqa: BLE001
            log(f"[{cell}] cannot flatten the source cell: {e}")
            recs[cell] = {"error": str(e)}
            continue
        recs[cell] = runner(cd, arm, client, log)
        register_cell(cell, cd["view"])
    top = recs.get(top_cell, {})
    fin = out / "final"
    if fin.exists():
        shutil.rmtree(fin)
    shutil.copytree(work, fin, ignore=shutil.ignore_patterns("runs", "lvs", "*.png", "*.svg"))
    rec = {"cid": cid or deck.stem, "arm": arm if isinstance(arm, str) else arm.name, "hierarchical": True,
           "cells": order, "top": top_cell, "electrical_ok": all(r.get("electrical_ok") for r in recs.values()),
           "score": sum((r.get("score") or 0) for r in recs.values()),
           "model_cost_usd": round(sum((r.get("model_cost_usd") or 0) for r in recs.values()), 4),
           "wall_s": round(sum((r.get("wall_s") or 0) for r in recs.values()), 2),
           "lvs": top.get("lvs"), "selected": top.get("selected"),
           "cell_records": {k: {x: v.get(x) for x in ("selected", "electrical_ok", "score", "lvs", "model_cost_usd",
                                                      "wall_s", "n_versions", "driver")} for k, v in recs.items()}}
    (out / "design.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return rec


__all__ = ["run_design", "cells_of", "cell_view", "cell_views", "prepare_cell", "register_cell"]
