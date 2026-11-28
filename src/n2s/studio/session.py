"""Design session (round 7): versions of one drawing, each staged, saved, reopened, re-netlisted and verified.

Invariant (project goal): the picture the model looks at, the file the checks read and the file that is delivered are
the same file. Every version goes through `stage`:

  1. write the drawing as an xschem .sch into a staging directory (n2s.io.xschem.write_xschem);
  2. xschem re-saves it (load + saveas) -> the saved file is the version's file; its sha256 identifies the version;
  3. the saved file is reopened and read back into the IR (n2s.io.xschem.read_xschem) - checks and pictures use the
     read-back drawing, never the in-memory one;
  4. xschem netlists the saved file; the netlist is compared with the input deck: name-bound (devices, models,
     parameters, ports, with split/merged-net blame; visible labels checked) and anonymous isomorphism;
  5. steps 2-4 run twice; both passes must give the same sha and the same verdicts (round-trip determinism);
  6. the picture is rendered from the saved file (sha stamped) and the drawing checker runs on the read-back IR.

Mutual inductances (K cards) are netlist elements without pins: the writer adds every coupling of the deck that the
drawing lacks as an annotation (deterministic, connectivity-neutral; recorded in checks['couplings_added'] and the
note); a drawn coupling that differs from the deck is kept and fails the comparison; a drawn annotation that lies
on or over the drawing is moved below it (checks['couplings_moved']), so every path gives the same clean picture.

Sub-circuit instances: a draft may use the generic n2s_sub<n>.sym or the role-sided named-pin block of the
definition (`<model>.sym`, io/xschem_hier.role_blocks), which the session writes into its job directory; either is
staged like an engine block (a drawn cell gets its cell symbol and .sch, an opaque cell an n2s_blk_* block).

A version is deliverable iff it is name-bound exact, isomorphic, round-trip stable and has no gate-eligible
drawcheck error. Only deliverable versions can be finalized; `finalize` copies the version's saved file (sha
checked again) to out/final/.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..drawing import Drawing


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass
class Version:
    idx: int
    tag: str                                   # "rules", "prior", "plan", "ops1", ...
    parent: int | None
    source: str                                # engine | ops | tcl | import
    plan: dict | None = None
    ops: list = field(default_factory=list)
    dir: str = ""
    sch: str = ""                              # the saved file (xschem's own save form)
    sha: str = ""
    png: str = ""
    checks: dict = field(default_factory=dict)
    metrics: dict = field(default_factory=dict)
    deliverable: bool = False
    rung: int | None = None
    t_stage: float = 0.0
    note: str = ""

    def summary(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k not in ("plan", "ops")}


class Session:
    """One netlist, many versions. `out` holds v<k>/ directories, versions.jsonl and final/."""

    def __init__(self, deck_text: str, out, name: str = "design", *, render: bool = True,
                 time_limit: float = 5.0):
        from ..bench7 import load_design
        from ..recognize import recognize

        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.name = name
        self.deck_text = deck_text
        (self.out / "input.sp").write_text(deck_text)
        self.circuit = load_design(deck_text, name, flatten=False)
        from ..netlist import model_cards
        self.models = model_cards(deck_text)        # polarity of model-named devices in xschem's netlist
        self.st = recognize(self.circuit)
        # role-sided named-pin block symbols of the sub-circuits the cell instances (<model>.sym), shipped into the job
        # directory for editor-scripting drafts; from_sch reads drafts with this directory in the symbol path
        from ..io.xschem_hier import role_blocks, ship_role_blocks
        self.blocks = role_blocks(self.circuit)
        if self.blocks:
            ship_role_blocks(self.blocks, self.out)
        self.versions: list[Version] = []
        self.render = render
        self.time_limit = time_limit
        self.final: Version | None = None
        self._cell_cache: dict = {}

    # ------------------------------------------------------------------ create versions
    def from_plan(self, plan: dict | None, tag: str, parent: int | None = None, seed: int = 0) -> Version:
        from ..engine7 import realize_plan

        r = realize_plan(self.circuit, plan or {}, time_limit=self.time_limit, seed=seed, st=self.st)
        v = self.stage(r.drawing, tag=tag, parent=parent, source="engine", plan=plan or {})
        v.rung = r.rung
        v.metrics["gen_time"] = round(r.gen_time, 2)
        v.metrics["route_failed"] = r.info.get("route_failed")
        if r.info.get("islands") is not None:      # the placement mode (ops.adherence reads plan["islands"] from it)
            v.metrics["islands"] = r.info["islands"]
        if r.info.get("label_policy") is not None:  # the label policy's nets (ops.adherence reads label_policy)
            v.metrics["label_policy"] = r.info["label_policy"]
        if r.info.get("ports") is not None:         # the port policy's record (ops.adherence reads port_policy)
            v.metrics["ports"] = r.info["ports"]
        if r.info.get("compact") is not None:       # the compaction record (ops.adherence reads compact)
            v.metrics["compact"] = r.info["compact"]
        if r.info.get("text_clear") is not None:    # the text reservation record (ops.adherence reads text_clear)
            v.metrics["text_clear"] = r.info["text_clear"]
        if r.info.get("rails") is not None:         # the extra rails (ops.adherence reads rails "auto")
            v.metrics["rails"] = {k: r.info["rails"].get(k) for k in ("mode", "supply", "ground")}
        if r.info.get("axis_policy") is not None:   # the two-terminal axis policy (ops.adherence reads axis_policy)
            v.metrics["axis_policy"] = r.info["axis_policy"]
        if r.info.get("route_tree") is not None:    # where the router started each tree (ops.adherence: route_tree)
            v.metrics["route_tree"] = r.info["route_tree"]
        if r.info.get("label_pitch") is not None:   # the pitch rung the plan's label nets chose (ops.adherence)
            v.metrics["label_pitch"] = r.info["label_pitch"]
        if (plan or {}).get("pin"):       # pinned placement (n2s.pinplace): what it split / filled / could not do,
            v.metrics["pin"] = {"pinned": bool(r.info.get("pinned")), "splits": r.info.get("pin_splits", []),
                                **(r.info.get("pin") or {}),           # and whether it was refused or relaxed
                                **{k[4:]: r.info[k] for k in ("pin_refused", "pin_relaxed") if k in r.info}}
        self._log(v)
        return v

    def from_drawing(self, dr: Drawing, tag: str, parent: int | None, ops: list | None = None,
                     source: str = "ops") -> Version:
        v = self.stage(dr, tag=tag, parent=parent, source=source, ops=ops or [])
        self._log(v)
        return v

    def from_sch(self, sch_path, tag: str, parent: int | None, ops: list | None = None,
                 source: str = "tcl") -> Version:
        """A version from an edited .sch (editor scripting): the file is read back and staged like any other
        drawing, so an edit that changes connectivity is caught by the gate and blamed. Symbols are looked up next to
        the file first, then in the job directory (the shipped role blocks, `self.blocks`), the house library and
        xschem's library."""
        from ..io import xschem as XS

        dr = XS.read_xschem(sch_path, extra_dirs=(self.out,))
        v = self.stage(dr, tag=tag, parent=parent, source=source, ops=ops or [])
        if parent is not None and self.versions[parent].plan is not None:
            v.plan = self.versions[parent].plan      # the plan the edited drawing came from
        self._log(v)
        return v

    # ------------------------------------------------------------------ the gate
    def stage(self, dr: Drawing, *, tag: str, parent, source: str, plan=None, ops=None) -> Version:
        from ..io import xschem as XS

        # role block instances keep the role geometry in any orientation: this session's role blocks, for this
        # thread only (merge review finding 1: a process-wide registry was replaced by a pair staged in another
        # thread while this one drew its cells, so its draft failed or its cell symbol lost the role sides)
        with XS.using_role_blocks(self.blocks):
            return self._stage(dr, tag=tag, parent=parent, source=source, plan=plan, ops=ops)

    def _stage(self, dr: Drawing, *, tag: str, parent, source: str, plan=None, ops=None) -> Version:
        from .. import drawcheck as DC
        from .. import verify as V
        from ..fidelity import compactness
        from ..io import xschem as XS

        t0 = time.time()
        idx = len(self.versions)
        d = self.out / f"v{idx}"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        v = Version(idx=idx, tag=tag, parent=parent, source=source, plan=plan, ops=list(ops or []), dir=str(d))
        from ..io.xschem_hier import drawable_cells, write_design

        ports = {m: s.ports for m, s in (self.circuit.subckts or {}).items()}
        cells = drawable_cells(self.circuit, self.deck_text)
        if cells and not any(x.kind == "subckt" and x.name in dr.devices for x in self.circuit.devices):
            cells = []   # a flat drawing (no instance of the deck drawn, e.g. the EEschematic arm's flattened deck):
            #              no cell schematic is drawn or delivered; the gate compares the flattened top as before
        xd = [d]                                                   # cell .sch/.sym live next to the top
        passes = []
        # mutual inductances (K cards) the drawing lacks are completed by the writer from the deck (a connectivity-
        # neutral annotation, xschem.completed_couplings); a drawn coupling that contradicts the deck is kept and
        # reported by the comparison. Recorded per version.
        added = [k.name for k in XS.missing_couplings(dr, self.circuit)]
        moved = [k.name for k in XS.misplaced_couplings(dr)]   # drawn annotations on the drawing: re-placed below
        try:
            if cells:   # hierarchy kept: one editable cell schematic + subcircuit symbol per drawable definition
                info = write_design(dr, self.circuit, self.deck_text, d, top_name="stage",
                                    time_limit=self.time_limit, cell_cache=self._cell_cache)
                first = Path(info["top"])
                v.metrics["cells"] = {m: {k: x for k, x in c.items() if k != "sch"} for m, c in info["cells"].items()}
                v.metrics["primitive_blocks"] = info["primitive"]
                added += [f"{m}/{k}" for m, c in info["cells"].items() for k in c.get("couplings_added", [])]
            else:
                first = XS.write_xschem(dr, d / "stage.sch", circuit=self.circuit)
            if added:
                v.note += f"couplings added by the framework: {', '.join(added)}; "
            if moved:
                v.note += f"coupling annotations moved below the drawing: {', '.join(moved)}; "
            cur = first
            last_sha = None
            last_back = None
            from ..netlist import flatten_circuit
            big_ckt = len(self.circuit.devices) >= 80 or (
                bool(self.circuit.subckts) and len(flatten_circuit(self.circuit).devices) >= 80
            )
            for k in (1, 2):
                saved = XS.resave(cur, d / f"pass{k}.sch", extra_dirs=xd)
                sv_sha = sha256(saved)
                back = last_back if (last_back is not None and sv_sha == last_sha) else XS.read_xschem(saved, extra_dirs=xd)
                last_sha, last_back = sv_sha, back
                drawn = XS.xschem_circuit(saved, extra_dirs=xd, ports=ports, models=self.models)  # xschem's netlist
                nr = V.compare_named(self.circuit, drawn, labels=back)
                if big_ckt and nr.ok:
                    ir = V.IsoResult(exact=True, mode="lenient")
                elif big_ckt:
                    ir = V.iso(self.circuit, drawn, budget=40_000)
                else:
                    ir = V.iso(self.circuit, drawn)
                passes.append({"sha": sv_sha, "named_ok": bool(nr.ok),
                               "diffs": [str(x)[:240] for x in list(getattr(nr, "diffs", []))[:20]],
                               "iso": ir.exact, "iso_mode": getattr(ir, "mode", None)})
                cur = saved
            final_sch = d / "design.sch"
            shutil.copyfile(cur, final_sch)
            v.sch, v.sha = str(final_sch), sha256(final_sch)
            stable = passes[0]["sha"] == passes[1]["sha"] and \
                {k: passes[0][k] for k in ("named_ok", "iso", "diffs")} == \
                {k: passes[1][k] for k in ("named_ok", "iso", "diffs")}
            back = last_back if (last_back is not None and v.sha == last_sha) else XS.read_xschem(final_sch, extra_dirs=xd)
            (d / "drawing.json").write_text(back.to_json())
            findings = DC.check(back)
            (d / "findings.json").write_text(json.dumps(findings, default=str))
            v.checks = {"named_ok": passes[-1]["named_ok"], "diffs": passes[-1]["diffs"], "iso": passes[-1]["iso"],
                        "iso_mode": passes[-1]["iso_mode"], "stable": stable, "passes": passes,
                        "findings": DC.summary(findings), "gate_failed": DC.gate_failed(findings)}
            if added:
                v.checks["couplings_added"] = added
            if moved:
                v.checks["couplings_moved"] = moved
            v.metrics.update(compactness(back))
            v.deliverable = bool(v.checks["named_ok"] and v.checks["iso"] and stable and not v.checks["gate_failed"])
            if self.render:
                try:
                    from ..io.render import render_sch
                    png = render_sch(final_sch, d / "design.png", extra_dirs=xd)
                    v.png = str(png)
                    if sha256(final_sch) != v.sha:   # the picture must come from the delivered file
                        raise RuntimeError("file changed while rendering")
                except Exception as e:  # noqa: BLE001
                    v.note += f"render: {type(e).__name__}: {str(e)[:160]}; "
        except Exception as e:  # noqa: BLE001
            v.checks = {"error": f"{type(e).__name__}: {str(e)[:400]}", "passes": passes}
            v.deliverable = False
        v.t_stage = round(time.time() - t0, 2)
        self.versions.append(v)
        return v

    # ------------------------------------------------------------------ selection and delivery
    def drawing(self, idx: int) -> Drawing:
        return Drawing.from_json((Path(self.versions[idx].dir) / "drawing.json").read_text())

    def deliverable(self) -> list[Version]:
        return [v for v in self.versions if v.deliverable]

    def finalize(self, idx: int) -> Version:
        v = self.versions[idx]
        if not v.deliverable:
            raise ValueError(f"v{idx} is not deliverable: {v.checks.get('diffs') or v.checks.get('error')}")
        if sha256(v.sch) != v.sha:
            raise RuntimeError(f"v{idx}: saved file changed after verification")
        fin = self.out / "final"
        if fin.exists():
            shutil.rmtree(fin)
        fin.mkdir()
        shutil.copyfile(v.sch, fin / "design.sch")
        for m in (v.metrics.get("cells") or {}):            # hierarchy: the cell schematics and their symbols
            for ext in (".sch", ".sym"):
                src = Path(v.dir) / f"{m}{ext}"
                if src.exists():
                    shutil.copyfile(src, fin / src.name)
        for sym in Path(v.dir).glob("n2s_blk_*.sym"):        # generated primitive block symbols
            shutil.copyfile(sym, fin / sym.name)
        for sym in Path(v.dir).glob("n2s_dev_*.sym"):        # generated device symbols (xschem.device_symbol)
            shutil.copyfile(sym, fin / sym.name)
        if v.png:
            shutil.copyfile(v.png, fin / "design.png")
        shutil.copyfile(Path(v.dir) / "drawing.json", fin / "drawing.json")
        (fin / "record.json").write_text(json.dumps({"version": v.summary(), "sha256": v.sha}, indent=1, default=str))
        if sha256(fin / "design.sch") != v.sha:
            raise RuntimeError("delivered file differs from the verified file")
        self.final = v
        return v

    def _log(self, v: Version):
        with (self.out / "versions.jsonl").open("a") as f:
            f.write(json.dumps({**v.summary(), "plan": v.plan, "ops": v.ops}, default=str) + "\n")
