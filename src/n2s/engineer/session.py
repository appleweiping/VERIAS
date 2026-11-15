"""Engineering session (round 6): one circuit, one arm, a sequence of verified drawing VERSIONS.

    s = Session(deck, out_dir, cid, arm)
    v = s.from_draft(draft, tag, plan)       engine drawing -> xschem objects -> built by xschem -> saved
    v = s.from_tcl(tcl, tag)                 editor script on the current saved drawing
Every version goes through the same pipeline:
    save (xschem) -> reopen check (load + save again = identical bytes) -> xschem netlist -> name-bound + Netgen check
    against the input deck -> house-rule review -> render of the saved file
and is recorded under <out>/steps/NNN_<tag>/ with the .sch, picture, netlist, checks and the plan, plus the .sch
sha256 that ties the picture, the checked netlist and the file together. `select()` picks the delivered version:
electrically exact versions only, lowest house score (ties: the smaller drawing, then the latest; selection_key). `finalize()` copies it with its symbols.
"""
from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path


_CODE_VERSION = None


def deliverable(electrical_ok, engine_info) -> bool:
    """A version that may be delivered (Session.select and scripts/r6_reselect.py): electrically exact and not the
    intermediate redraw of an operations action (workbench: only the result of the action is a candidate)."""
    return bool(electrical_ok) and not (engine_info or {}).get("intermediate")


def selection_key(score, metrics, idx) -> tuple:
    """The ONE 'best' delivery key (Session.select and scripts/r6_reselect.py): lowest house score; exact score ties
    -> the smaller drawing (review metrics width x height, round 6b); then the latest version."""
    m = metrics or {}
    return (float("inf") if score is None else score, float(m.get("width") or 0) * float(m.get("height") or 0), -idx)


def code_version() -> str:
    """Identity of the code that draws: the git tree hashes of src/ and probe/ at HEAD, plus a hash of uncommitted
    changes (tracked and untracked files) under them (round 6b: every run record says which code drew it; round 6
    mixed engine versions between arms on 13 pairs). Tree hashes, not the HEAD commit: a commit of results or
    scripts during a run does not change the drawing code and must not look like a version change."""
    global _CODE_VERSION
    if _CODE_VERSION is None:
        import hashlib
        import subprocess
        root = Path(__file__).resolve().parents[3]

        def git(*a, timeout=60):
            return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, timeout=timeout).stdout
        try:
            trees = git("rev-parse", "HEAD:src", "HEAD:probe", timeout=20).split()
            if not trees:
                raise RuntimeError("no git tree")
            h = hashlib.sha256(" ".join(trees).encode()).hexdigest()[:12]
            dirty = git("diff", "HEAD", "--", "src", "probe")
            for f in sorted(git("ls-files", "--others", "--exclude-standard", "--", "src", "probe").split()):
                if not f.endswith((".pyc",)):
                    dirty += f + "\n" + (root / f).read_text(encoding="utf-8", errors="replace")
            _CODE_VERSION = "t" + h + (f"+{hashlib.sha256(dirty.encode()).hexdigest()[:10]}" if dirty.strip() else "")
        except Exception:  # noqa: BLE001 - not a git checkout
            _CODE_VERSION = "unknown"
    return _CODE_VERSION


@dataclass
class Version:
    idx: int
    tag: str
    dir: Path
    sch: Path
    png: Path
    sha256: str
    electrical_ok: bool
    lvs: dict
    review: dict
    plan: object = None
    fidelity: dict = field(default_factory=dict)
    origin: str = ""             # 'engine' | 'tcl'
    parent: int | None = None
    seconds: float = 0.0
    error: str = ""
    engine_info: dict = field(default_factory=dict)      # how the engine drew it (rung, ...): the L3 check
    ir: object = field(default=None, repr=False, compare=False)   # round 6b v4: the drawn Schematic (in memory only)

    @property
    def score(self) -> float:
        return self.review.get("score", float("inf")) if self.review else float("inf")

    def summary(self) -> dict:
        return {"idx": self.idx, "tag": self.tag, "origin": self.origin, "parent": self.parent,
                "electrical_ok": self.electrical_ok, "score": self.score, "sha256": self.sha256,
                "metrics": (self.review or {}).get("metrics", {}), "lvs": (self.lvs or {}).get("summary"),
                "fidelity": self.fidelity, "seconds": round(self.seconds, 2), "error": self.error,
                "engine_info": self.engine_info, "sch": str(self.sch), "png": str(self.png)}


def _engine_info(draft) -> dict:
    """How the engine drew a draft (for checks L3 and the feedback): rung, whether it is an all-label fallback (plan
    path: rung >= 100; rule search: rung >= 4), the nets its router could not complete at the smaller rungs."""
    src = getattr(draft, "source", "") or ""
    fb = draft.rung >= (4 if src == "rules" else 100)
    failed = sorted({n for f in (getattr(draft, "info", {}) or {}).get("rung_failures", [])
                     for n in f.get("route_failed", [])})
    return {"rung": draft.rung, "fallback": bool(fb), "route_failed": failed[:8]}


class Session:
    def __init__(self, deck, out_dir, cid: str | None = None, arm: str = "", engine=None, seed: int = 0,
                 workdir=None, c_ref=None, cell: str | None = None):
        from ..xs.editor import Editor
        from .analysis import brief
        from .engine import Engine
        self.deck = Path(deck)
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / "steps").mkdir(exist_ok=True)
        self.eng = engine or Engine(self.deck, cid, seed=seed)
        self.cid = cid or self.eng.cid
        self.cell = cell or "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in self.cid.removeprefix("al_"))
        self.arm = arm
        self.ed = Editor(Path(workdir) if workdir else self.out / "work", cell=self.cell)
        self.c_ref = c_ref if c_ref is not None else self.eng.c      # what the saved drawing is checked against
        self.netlist_text = self.deck.read_text(encoding="utf-8", errors="replace")
        b = brief(self.eng, self.netlist_text)
        self.brief_text, self.facts = b["text"], b["data"]
        (self.out / "brief.md").write_text(self.brief_text, encoding="utf-8")
        (self.out / "facts.json").write_text(json.dumps(self.facts, indent=1), encoding="utf-8")
        shutil.copy2(self.deck, self.out / f"input{self.deck.suffix or '.sp'}")
        self.versions = []
        self.events = []
        self.code_version = code_version()           # stamped when the session starts (round-6b review)
        self.t0 = time.perf_counter()
        self.model_calls = []
        meta = self.out / "session_meta.json"
        if not meta.exists():
            meta.write_text(json.dumps({"deck": str(self.deck.resolve()), "cid": self.cid, "arm": arm, "seed": seed},
                                       indent=1), encoding="utf-8")

    @classmethod
    def load(cls, out_dir, engine=None, workdir=None, c_ref=None, cell=None) -> "Session":
        """Re-open a session directory (CLI use): engine re-parsed (or given: a cell of a hierarchical design),
        versions read back from steps/*/version.json, events and model calls restored (round 6b)."""
        from .plan import validate
        out = Path(out_dir)
        meta = json.loads((out / "session_meta.json").read_text(encoding="utf-8"))
        s = cls(meta["deck"], out, meta["cid"], meta.get("arm", ""), seed=meta.get("seed", 0), engine=engine,
                workdir=workdir, c_ref=c_ref, cell=cell)
        ev = out / "events.json"
        if ev.exists():
            s.events = json.loads(ev.read_text(encoding="utf-8"))
            s.t0 -= float(meta.get("elapsed_s", 0.0))
        for vd in sorted((out / "steps").iterdir()):
            vj = vd / "version.json"
            if not vj.exists():
                continue
            d = json.loads(vj.read_text(encoding="utf-8"))
            plan = None
            if (vd / "plan.json").exists():
                plan = validate(json.loads((vd / "plan.json").read_text(encoding="utf-8")), s.eng.c,
                                rails=s.facts.get("supply", []) + s.facts.get("ground", []), source="saved")
            s.versions.append(Version(d["idx"], d["tag"], vd, vd / Path(d["sch"]).name, vd / Path(d["png"]).name,
                                      d["sha256"],
                                      d["electrical_ok"], d.get("lvs_detail") or {}, {"score": d["score"],
                                      "metrics": d.get("metrics", {}), "findings": d.get("findings", [])},
                                      plan, d.get("fidelity") or {}, d.get("origin", ""), d.get("parent"),
                                      d.get("seconds", 0.0), d.get("error", ""), d.get("engine_info") or {}))
        # the cell's drawing in the shared editor directory: the DELIVERED version if the session was finalized
        # (round-6b review: re-opening a delivered child overwrote the drawing its parents use), else the latest
        keep = s.versions[-1] if s.versions else None
        sj = out / "session.json"
        if sj.exists():
            sel = json.loads(sj.read_text(encoding="utf-8")).get("selected")
            keep = next((v for v in s.versions if v.idx == sel), keep)
        if keep is not None and keep.sch.exists():
            shutil.copy2(keep.sch, s.ed.sch)
        calls = out / "model_calls.json"
        if calls.exists():
            s.model_calls = json.loads(calls.read_text(encoding="utf-8"))
        return s

    def persist(self):
        """Keep what a later process needs (CLI): events, model calls and the elapsed time."""
        (self.out / "events.json").write_text(json.dumps(self.events, indent=1, default=str), encoding="utf-8")
        (self.out / "model_calls.json").write_text(json.dumps(self.model_calls, indent=1, default=str),
                                                   encoding="utf-8")
        mp = self.out / "session_meta.json"
        if mp.exists():
            meta = json.loads(mp.read_text(encoding="utf-8"))
            meta["elapsed_s"] = round(time.perf_counter() - self.t0, 2)
            mp.write_text(json.dumps(meta, indent=1), encoding="utf-8")

    # ------------------------------------------------------------------------------------------ versions
    def _record(self, tag, origin, plan=None, fidelity=None, parent=None, t0=None, error="", build=None,
                engine_info=None) -> Version:
        from ..xs.editor import sha256_file
        from ..xs.verify import check
        from .checks import review
        idx = len(self.versions)
        vd = self.out / "steps" / f"{idx:03d}_{tag}"
        vd.mkdir(parents=True, exist_ok=True)
        if build is not None and not build.get("ok"):
            # nothing was saved: the version has no drawing (sch/png do not exist), and the editor file is put back
            # to the last version that was built, so the next edit or review starts from a real drawing
            good = [x for x in self.versions if x.sch.exists() and x.sch != self.ed.sch]
            if good:
                shutil.copy2(good[-1].sch, self.ed.sch)
            for stale in (vd / f"{self.cell}.sch", vd / "drawing.png", vd / "drawing.svg", vd / "xschem_netlist.spice"):
                if stale.exists():                 # left by an earlier attempt of the same job
                    stale.unlink()
            v = Version(idx, tag, vd, vd / f"{self.cell}.sch", vd / "drawing.png", "", False,
                        {"summary": "build failed"}, {}, plan, fidelity or {}, origin, parent,
                        time.perf_counter() - (t0 or time.perf_counter()), error=build.get("error", "xschem build failed"))
            self._save(v)
            return v
        reo = self.ed.reopen_check()
        lvs = check(self.ed, self.c_ref, self.deck)
        lvs["reopen"] = reo
        rev = review(self.ed.sch, self.eng.c, self.facts, plan, engine_info)
        sch = vd / f"{self.cell}.sch"
        shutil.copy2(self.ed.sch, sch)
        for f in self.ed.dir.glob("*.sym"):            # self-contained snapshot: the file opens with its symbols
            shutil.copy2(f, vd / f.name)
        shutil.copy2(self.ed.dir / "xschemrc", vd / "xschemrc")
        side = self.ed.dir / f"{self.cell}.n2s.json"
        if side.exists():                               # this version's own sidecar (labels, name map)
            shutil.copy2(side, vd / side.name)
        pic = self.ed.render(png=vd / "drawing.png", svg=vd / "drawing.svg")
        sha = sha256_file(sch)
        assert sha == pic["sch_sha256"], "render was not made from the recorded file"
        xs_net = self.ed.dir / f"{self.cell}.xschem.spice"
        if xs_net.exists():
            shutil.copy2(xs_net, vd / "xschem_netlist.spice")
        ok = bool(lvs.get("ok")) and reo.get("ok", False)
        v = Version(idx, tag, vd, sch, vd / "drawing.png", sha, ok, lvs, rev, plan, fidelity or {}, origin, parent,
                    time.perf_counter() - (t0 or time.perf_counter()), error=error, engine_info=dict(engine_info or {}))
        self._save(v)
        return v

    def _save(self, v: Version):
        if v.plan is not None:
            (v.dir / "plan.json").write_text(v.plan.to_json(), encoding="utf-8")
        (v.dir / "version.json").write_text(json.dumps({**v.summary(), "lvs_detail": v.lvs,
                                                        "findings": (v.review or {}).get("findings", [])},
                                                       indent=1, default=str), encoding="utf-8")
        self.versions.append(v)
        self.events.append({"t": round(time.perf_counter() - self.t0, 2), "version": v.idx, "tag": v.tag,
                            "ok": v.electrical_ok, "score": v.score})

    def score_draft(self, draft, plan=None) -> dict:
        """House review of an engine draft BEFORE it is built (round 6b: Engine.draw_plan compares variants of one
        plan): the same presentation and house objects the build would use, parsed in memory, reviewed by the same
        checks. The presented copy is kept on the draft, so building the chosen variant presents it only once."""
        from ..xs.house import house_doc, objects_to_sch
        from ..xs.read import parse_sch
        from .checks import review_doc
        sch, prep = self.eng.present(draft)
        draft.presented = (sch, prep)
        dirs = dict(getattr(plan, "port_dirs", {}) or {}) if plan is not None else {}
        doc = house_doc(sch, self._with_dirs(dirs), cell=self.cell)
        sdoc = parse_sch(objects_to_sch(doc), symbols=doc.symbols)
        return review_doc(sdoc, self.eng.c, self.facts, plan, {"rung": draft.rung})

    house_select = True     # round 6b v3: False (the house-rules ablation) - the engine's default variant, no house choice

    def draw_plan(self, plan):
        """The engine's drawing of a plan, variant chosen by this session's house review (see score_draft); without
        the house rules (house_select False) the engine's default (uniform) variant."""
        if not self.house_select:
            return self.eng.draw_plan(plan, scorer=None)
        return self.eng.draw_plan(plan, scorer=lambda d: self.score_draft(d, plan))

    def from_draft(self, draft, tag: str, plan=None, present: bool = True, parent: int | None = None,
                   origin: str = "engine") -> Version:
        """Engine drawing -> house xschem objects -> built by xschem (tcl script) -> recorded version."""
        from ..xs.house import house_doc
        t0 = time.perf_counter()
        sch = draft.sch
        if present:
            sch, prep = getattr(draft, "presented", None) or self.eng.present(draft)
            self.events.append({"present": prep})
        dirs = dict(getattr(plan, "port_dirs", {}) or {}) if plan is not None else {}
        c = self._with_dirs(dirs)
        doc = house_doc(sch, c, cell=self.cell)
        b = self.ed.build(doc, tag=f"build_{tag}")
        v = self._record(tag, origin, plan=plan, fidelity=getattr(draft, "fidelity", {}), t0=t0, build=b, parent=parent,
                         error="" if draft.verified else "engine certificate failed for this draft",
                         engine_info=_engine_info(draft))
        v.ir = sch
        self._save_drawing(v)
        (v.dir / "build.tcl").write_text(Path(b["script"]).read_text(encoding="utf-8"), encoding="utf-8")
        (v.dir / "engine.json").write_text(json.dumps({"metrics": draft.metrics, "rung": draft.rung,
                                                       "verified": draft.verified, "labels": sorted(draft.labels),
                                                       "port_sides": draft.port_sides,
                                                       "info": {k: x for k, x in draft.info.items() if k != "pool"}},
                                                      indent=1, default=str), encoding="utf-8")
        return v

    def _save_drawing(self, v):
        """Round 6b v4: the version's drawing in the editor drawing format (drawing.json, with the engine-generated
        text cells), so script finishing (Workbench get_drawing / set_drawing) also works in a later process (CLI).
        Best effort: a drawing the format cannot express has no drawing.json."""
        try:
            from ..baselines.llm_direct import direct_library, from_schematic, generated_text
            from .loop import baseline_cfg
            cfg = baseline_cfg(self.eng)
            with self.eng.ctx.rails_ctx():
                lib = direct_library(self.eng.c, cfg=cfg)
                obj = from_schematic(v.ir, self.eng.c, cfg=cfg, lib=lib)
            (v.dir / "drawing.json").write_text(json.dumps({"drawing": obj, "generated_text": generated_text(v.ir)}),
                                                encoding="utf-8")
        except Exception:  # noqa: BLE001 - optional: finishing then needs the drawing in memory
            pass

    def from_tcl(self, tcl: str, tag: str, base: Version | None = None) -> Version:
        """Run an editor script on a version's saved drawing (default: the current one)."""
        t0 = time.perf_counter()
        if base is not None and base.sch.exists() and base.sch.resolve() != self.ed.sch.resolve():
            shutil.copy2(base.sch, self.ed.sch)
            side = base.dir / f"{self.cell}.n2s.json"        # round 6b: the base drawing's own sidecar (labels,
            if side.exists():                                # name map), not the last build's
                shutil.copy2(side, self.ed.dir / side.name)
        parent = base.idx if base is not None else (self.versions[-1].idx if self.versions else None)
        r = self.ed.apply(tcl, tag=f"edit_{tag}")
        src = base or (self.versions[-1] if self.versions else None)
        ei = {k: x for k, x in (src.engine_info or {}).items() if k != "ops_rejected"} if src is not None else None
        v = self._record(tag, "tcl", plan=src.plan if src is not None else None, parent=parent, t0=t0, build=r,
                         error="" if r["ok"] else r["error"], engine_info=ei,
                         fidelity=dict(src.fidelity or {}) if src is not None else None)
        (v.dir / "edit.tcl").write_text(tcl, encoding="utf-8")
        return v

    def _with_dirs(self, dirs: dict):
        if not dirs:
            return self.eng.c
        import copy
        c = copy.copy(self.eng.c)
        iface = copy.deepcopy(getattr(c, "interface", None))
        if iface is not None:
            from dataclasses import replace
            iface.ports = [replace(p, direction=dirs[p.name]) if p.name in dirs else p for p in iface.ports]
            c.interface = iface
        return c

    def restore(self, v: Version):
        shutil.copy2(v.sch, self.ed.sch)

    # ------------------------------------------------------------------------------------------ selection
    def structure_similarity(self, v: Version, anchor: Version) -> float:
        """Reference-free agreement of v's device arrangement with anchor's (designer-fidelity position terms with
        anchor as the 'reference': order in x (mirror-invariant) and y, rows and columns)."""
        from ..designer_fidelity import Reference, score
        from .evaluate import layout_from_xsch
        try:
            la = layout_from_xsch(anchor.sch, self.eng.c)
            lv = layout_from_xsch(v.sch, self.eng.c)
            ref = Reference(circuit=self.cid, layout=la, pairs=[], groups=[], merges={}, subckts=set(), rails=set(),
                            port_sides={}, abstract_kinds={})
            return float(score(lv, ref).get("DF_pos") or 0.0)
        except Exception:  # noqa: BLE001 - no similarity = not eligible
            return -1.0

    def _samples(self, ok: list) -> list:
        """The model's independent first plans among `ok` (tags 'plan', 'plan_s2', ...; engine drawings)."""
        return [v for v in ok if v.origin == "engine" and (v.tag == "plan" or v.tag.startswith("plan_s"))]

    def consensus_anchor(self) -> Version | None:
        """Round 6b (v2): the sample plan drawing the other samples agree with most (engineer.consensus; no
        reference is read); None without two exact samples."""
        from .consensus import consensus_pick, net_devices_of
        from .evaluate import layout_from_xsch
        ok = [v for v in self.versions if deliverable(v.electrical_ok, v.engine_info)]
        smp = self._samples(ok)
        if len(smp) < 2:
            return None
        lays = {}
        for v in smp:
            try:
                lays[v.idx] = layout_from_xsch(v.sch, self.eng.c)
            except Exception:  # noqa: BLE001 - a sample whose layout cannot be read does not vote
                continue
        if not lays:
            return None
        best, util = consensus_pick(lays, net_devices_of(self.eng.c),
                                    tiebreak={v.idx: (v.score if v.score is not None else 1e9) for v in smp})
        self.events.append({"consensus": {str(k): u for k, u in util.items()}, "consensus_pick": best})
        return next(v for v in smp if v.idx == best)

    def select(self, policy: str = "best", theta: float = 0.6) -> Version | None:
        """best: lowest house score; first / last; structure: lowest house score among the versions whose
        arrangement stays close (>= theta) to the model's plan (the first version), i.e. readability fixes inside
        the planned structure; the plan itself is always eligible. consensus (round 6b, v2): the anchor is the
        consensus sample (consensus_anchor; the first plan without two samples) and the other samples are not
        eligible - then as structure: the lowest house score among the anchor and the revisions close to it."""
        if policy not in ("best", "first", "last", "structure", "consensus"):
            raise ValueError(f"unknown delivery policy {policy!r} (best | first | last | structure | consensus, "
                             "or a version)")
        # an operations action that redraws and then edits records the redraw as an intermediate step: only the
        # result of the action is a candidate (round-6b review: otherwise ops arms get extra candidates)
        ok = [v for v in self.versions if deliverable(v.electrical_ok, v.engine_info)]
        # round 6b v4: a finished version (script finishing) is delivered by name only (loop 'finish'), never by a
        # policy, so every policy - and every derived arm - sees exactly the versions it saw before finishing
        ok = [v for v in ok if v.origin != "finish"]
        if not ok:
            return None
        if policy == "last":
            return ok[-1]
        if policy == "first":
            return ok[0]
        if policy == "consensus":
            anchor = self.consensus_anchor()
            if anchor is not None:
                others = {v.idx for v in self._samples(ok)} - {anchor.idx}
                ok = [v for v in ok if v.idx not in others]
            policy = "structure"
        else:
            anchor = None
        if policy == "structure":
            # round 6b: the anchor is the MODEL's first plan when there is one (a rules draft or redraw recorded
            # before it - CLI --draft, review arm - is not the planned structure); otherwise the first exact version
            planned = [v for v in ok if v.tag == "plan" and v.origin == "engine"]
            anchor = anchor or (planned[0] if planned else ok[0])
            sims = {v.idx: (1.0 if v is anchor else self.structure_similarity(v, anchor)) for v in ok}
            self.events.append({"structure_similarity": sims, "theta": theta})
            ok = [v for v in ok if sims[v.idx] >= theta]
        return min(ok, key=lambda v: selection_key(v.score, (v.review or {}).get("metrics"), v.idx))

    def deliver(self, idx: int, extra: dict | None = None) -> dict:
        """Deliver one named version (round 6b; CLI `finalize N`, the workbench's finalize(version=N)). A version that
        is not electrically exact is refused - round 6 silently delivered another version instead."""
        vs = {v.idx: v for v in self.versions}
        if idx not in vs:
            raise ValueError(f"no version {idx}")
        if not vs[idx].electrical_ok:
            raise ValueError(f"version {idx} is not electrically exact and cannot be delivered")
        return self.finalize(f"version:{idx}", extra=extra)

    def _save_version_json(self, v):
        """Rewrite a recorded version's version.json (after its record was amended, e.g. rejected operations)."""
        (v.dir / "version.json").write_text(json.dumps({**v.summary(), "lvs_detail": v.lvs,
                                                        "findings": (v.review or {}).get("findings", [])},
                                                       indent=1, default=str), encoding="utf-8")

    def finalize(self, policy: str = "best", extra: dict | None = None) -> dict:
        if policy.startswith("version:"):
            idx = int(policy.split(":", 1)[1])
            v = {x.idx: x for x in self.versions}.get(idx)
            if v is None or not v.electrical_ok or not v.sch.exists():      # the same refusal as deliver()
                raise ValueError(f"version {idx} is not an electrically exact drawing and cannot be delivered")
        else:
            v = self.select(policy)
        fin = self.out / "final"
        if fin.exists():
            shutil.rmtree(fin)
        fin.mkdir()
        rec = {"cid": self.cid, "arm": self.arm, "deck": str(self.deck), "policy": policy,
               "code_version": self.code_version,
               "n_versions": len(self.versions), "versions": [x.summary() for x in self.versions],
               "events": self.events, "model_calls": self.model_calls,
               "wall_s": round(time.perf_counter() - self.t0, 2), **(extra or {})}
        if v is None:
            rec.update(selected=None, electrical_ok=False)
        else:
            for f in self.ed.dir.glob("*.sym"):
                shutil.copy2(f, fin / f.name)
            shutil.copy2(v.sch, fin / f"{self.cell}.sch")
            for f in ("drawing.png", "drawing.svg", "xschem_netlist.spice", "plan.json", "version.json"):
                if (v.dir / f).exists():
                    shutil.copy2(v.dir / f, fin / f)
            (fin / "xschemrc").write_text((self.ed.dir / "xschemrc").read_text(), encoding="utf-8")
            side = v.dir / f"{self.cell}.n2s.json"            # the SELECTED version's sidecar, not the last build's
            if not side.exists():
                side = self.ed.dir / f"{self.cell}.n2s.json"
            if side.exists():
                shutil.copy2(side, fin / side.name)
            shutil.copy2(v.sch, self.ed.sch)       # the selected version is the cell's drawing for its parents
            rec.update(selected=v.idx, selected_tag=v.tag, electrical_ok=v.electrical_ok, score=v.score,
                       sha256=v.sha256, metrics=v.review.get("metrics", {}), lvs=v.lvs.get("summary"))
        cost = sum((m.get("cost_usd") or 0) for m in self.model_calls)
        rec["model_cost_usd"] = round(cost, 4)
        rec["model_tokens"] = {k: sum((m.get("usage") or {}).get(k, 0) or 0 for m in self.model_calls)
                               for k in ("input_tokens", "output_tokens", "cache_read", "cache_write")}
        (self.out / "session.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        return rec

    def close(self):
        self.ed.close()


__all__ = ["Session", "Version"]
