"""Engine adapter (round 6): the one drawing engine both access modes and every arm share.

    eng = Engine(deck_path, cid)            parse (strict r3 loader) + analysis context (probe.m3.context)
    eng.rules_draft(budget)                 round-4 production: designer-aware search, rule intent, no model
    eng.draw_plan(plan)                     a floor plan placed exactly, routed, named and certified
Each returns a Draft: the engine Schematic, its Placement, label nets, port sides, the certificate verdict, the
pitch rung (0-3 = plan realized with wires; >= 4 = fallback that turned signal nets into labels) and a fidelity
report (what of the plan the engine did / did not honour).
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field, replace
from pathlib import Path


# the frozen R3b / round-4 unique budget (results/round3b_final/formal_v4/manifest.json)
R3B_BUDGET = {"target": 24, "max_attempts": 256, "max_seconds": 900, "proxy_candidates": 16}


@dataclass
class Draft:
    sch: object
    pl: object
    labels: frozenset
    port_sides: dict
    verified: bool
    rung: int
    source: str
    metrics: dict = field(default_factory=dict)
    fidelity: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)


def _load(deck):
    from .loader import load_deck
    return load_deck(Path(deck))


class Engine:
    def __init__(self, deck, cid: str | None = None, seed: int = 0, item=None):
        from n2s.search import arrangement_context
        self.deck = Path(deck)
        self.item = item or _load(deck)
        if cid:
            self.item["id"] = cid
        self.cid = self.item.get("id") or self.deck.stem
        self.c = self.item["circuit"]                 # the source circuit (verification reference)
        self.seed = seed
        from .loader import register_blackbox_symbols
        register_blackbox_symbols(self.c)
        self.hier = any(d.kind in ("subckt", "blackbox") for d in self.c.devices)
        if self.hier:
            # preserved hierarchy: definitions instantiated here are drawn as their own cells, not as cards
            for d in self.c.devices:
                if d.kind == "subckt":
                    sd = (self.c.subckts or {}).get(str(getattr(d.model, "text", d.model)))
                    if sd is not None:
                        sd.drawn = True
        self.ctx = arrangement_context(self.item, seed_block=seed)
        self.cfg = replace(self.ctx.cfg, coaxial=False, label_port="keep", port_bar=True)
        self.blackbox = any(d.kind == "blackbox" for d in self.c.devices)
        if self.hier:
            for d in self.ctx.c.devices:                 # cell symbols keep their orientation (inputs left)
                if d.kind in ("subckt", "blackbox") and d.name in self.ctx.infos:
                    self.ctx.infos[d.name].flippable = False
            # the draw.io certificate does not model cell symbols: the engine's inner gate is the structural
            # connectivity check; the saved xschem file is checked by xschem + Netgen as for every drawing
            self.cfg = replace(self.cfg, gate="bbstrict" if self.blackbox else "strict")
        self.gate = ("bbstrict" if self.blackbox else "strict") if self.hier else "verified"

    # ------------------------------------------------------------------------------------------ rule search
    @property
    def rails(self) -> list:
        return sorted(set(self.ctx.rm.supply) | set(self.ctx.rm.ground))

    def rules_draft(self, budget=None, skills: bool = False, mirror: bool = True) -> Draft:
        """Round-4 recommended configuration (`r4_run_designer.py --arms rules`): designer search under the rule
        intent, designer-objective selection, R3b unique budget; the direction mirror is applied.

        Round 6b: the search SELECTS under the round-6 drawing (round6_text_geometry, every round-6b representation
        switch off), so the rule baseline picks the round-6 arrangement; the chosen arrangement is then redrawn by the
        current engine. One exception is deliberate: certificate false-alarm fixes on the VERIFIER side (a cell's view
        marks every drawn cell definition as drawn, design.cell_view) apply to every arm, so where every round-6
        candidate failed on that false alarm (round 6 then fell back to idx 0, uncertified) candidates now certify and
        the designer objective selects among them (dev: the cdb_wl_double_tail_sense_amplifier top cell). Draft.metrics
        describe the DELIVERED drawing (the redraw when it certified); the search's own metrics of the chosen candidate
        are kept in info['search_metrics']."""
        from n2s.intent import apply_skills, rule_intent
        from probe.m3.designer_search import compile_intent, run_designer_method
        from probe.m3.drawing import normalize
        from probe.m3.unique_search import UniqueBudget
        t0 = time.perf_counter()
        it = rule_intent(self.ctx)
        if skills:
            it = apply_skills(it, self.ctx.c)
        b = budget if isinstance(budget, UniqueBudget) else UniqueBudget(**(budget or R3B_BUDGET))
        # round 6b: the search SELECTS the arrangement with the round-6 port placement (its designer objective - port
        # sides, labels - was built on it; the dev-audit port policy moved its choice on comparators), and the chosen
        # arrangement is then drawn with the current port policy, like every other arm
        pol = ("port_edge_auto", "label_port_edge", "port_band_pitch", "label_pieces", "port_anchor_mirror",
               "port_lead_level", "junction_gap", "rrr_variant", "passive_hang", "bulk_strap", "bulk_labels",
               "bulk_exit", "bjt_sub3", "rail_pin_join", "bulk_default", "declared_pins", "port_standalone", "outer_band")
        cfg_search = replace(self.cfg, **{k: False for k in pol if hasattr(self.cfg, k)})
        from n2s.realize import round6_text_geometry
        with round6_text_geometry():
            row = run_designer_method(self.ctx, cfg_search, it, budget=b, tag="rules")
        pool = row.pop("_pool")
        chosen = next(c for c in pool.cands if c.idx == row["selected_idx"])
        sch, pl = chosen.ev.sch, chosen.ev.pl

        def scal(m):
            return {k: v for k, v in (m or {}).items() if isinstance(v, (int, float, str, bool, type(None)))}
        redrawn, metrics = None, scal(chosen.m)
        if True:                            # the chosen arrangement drawn by the current engine
            from probe.m3.drawing import draw, measure
            sch2, rung2, ok2, text2 = draw(self.ctx, pl, frozenset(chosen.labels), cfg=self.cfg)
            if ok2:                         # certified (possibly at a wider pitch: recorded)
                sch, redrawn = sch2, rung2
                # the record describes the delivered drawing (measured with the current geometry, before the
                # direction mirror as in round 6); the search's metrics of the chosen candidate stay in info
                metrics = scal(measure(self.ctx, sch2, text2, True, rung2, frozenset(chosen.labels), self.cfg))
        mirrored = False
        if mirror and self.cfg.direction:
            comp = compile_intent(self.ctx, it)
            sch, _, mirrored, _ok = normalize(self.ctx, sch, comp["direction"], self.cfg)
            if mirrored:
                pl = _mirror_pl(pl)
        d = Draft(sch=sch, pl=pl, labels=frozenset(chosen.labels), port_sides=observed_port_sides(sch),
                  verified=bool(chosen.m.get("verified")) or redrawn is not None,
                  rung=int(chosen.m.get("rung", 0)) if redrawn is None else int(redrawn), source="rules",
                  metrics=metrics,
                  info={"n_candidates": len(pool.cands), "selected_idx": chosen.idx, "mirrored": mirrored,
                        "port_policy_redraw": redrawn, "search_metrics": scal(chosen.m),
                        "seconds": round(time.perf_counter() - t0, 2), "budget_status": row.get("budget_status"),
                        "intent": {"groups": it.groups, "pairs": it.pairs, "label_nets": it.label_nets}})
        d.info["pool"] = pool
        return d

    # ------------------------------------------------------------------------------------------ plan
    def draw_plan(self, plan, heuristic_gates: bool = True, scorer=None, variants=None) -> Draft:
        """Place the plan exactly (n2s.engineer.plan.compile_placement), orient unspecified gates by the engine
        heuristic, route with the plan's label nets and port sides, certify; pitch ladder then label fallback.

        Round 6b: with a `scorer` (draft -> house review, Session.score_draft) the plan is realized in several
        VARIANTS of the same slots - uniform pitch and compact columns (realize._compact_columns) - and the variant
        kept is the one that honours the plan best (certified; no all-label fallback; fewest fidelity problems: gate
        / port side mismatches, ports off the edge, engine labels, and among label rollbacks only clocks - a planned
        label drawn as a wire is not counted here, fidelity()['honoured_wires_ok']) and then has the lowest house
        score. Without a scorer: the uniform variant (round 6).

        Round 6b (Repr.rrr_variant): with a scorer, a variant whose rip-up-and-reroute TRADE-OFF pick differs from its
        fewest-crossings pick (route stats 'picks_differ') is drawn a second time with that pick (rrr_pick
        'tradeoff'; RRR_VARIANT_COMPACT only for the compact variant), and the house checker chooses among all.
        A variant may be given as compact (bool) or as (compact, rrr_pick)."""
        t0 = time.perf_counter()
        wired = []
        if getattr(self.cfg, "label_policy", True):
            # round 6b designer label convention: anonymous internal nodes the plan asked to label are wired (the
            # router still labels a net it cannot complete: engine_labels); recorded for the feedback and the audit
            kept, wired = policy_labels(plan, self.ctx.c)
            if wired:
                plan = replace(plan, labels=kept)
        variants = list(variants) if variants is not None else ([False, True, "rows"] if scorer is not None
                                                               else [False])
        specs = []
        for v in variants:
            if isinstance(v, dict):
                specs.append(dict(v))
            elif isinstance(v, tuple):              # (compact, rrr_pick)
                specs.append({"compact": bool(v[0]), "pick": v[1]})
            else:
                specs.append({"compact": bool(v), "rows": v == "rows"})
        if scorer is not None and getattr(self.cfg, "label_pieces", True) and _non_clock_labels(plan, self.ctx.c):
            # round 6b: wiring a labelled net's local pieces removes islands and needless labels but can add
            # crossings; both forms are drawn and the house review decides (islands/needless labels vs crossings)
            specs += [{**sp, "pieces": False} for sp in specs]

        def draw(sp):
            return self._draw_variant(plan, heuristic_gates, sp.get("compact", False), pieces=sp.get("pieces", True),
                                      rows=sp.get("rows", False), rrr_pick=sp.get("pick", "fewest"),
                                      band=sp.get("band", False))
        drafts = [draw(sp) for sp in specs]
        if scorer is not None and getattr(self.cfg, "rrr_variant", True):
            for sp, d in list(zip(specs, drafts)):
                rs = (getattr(d.sch, "meta", None) or {}).get("route_stats") or {}
                want = d.info.get("compact") or not self.RRR_VARIANT_COMPACT
                if want and d.info.get("rrr_pick") == "fewest" and rs.get("picks_differ"):
                    drafts.append(draw({**sp, "pick": "tradeoff"}))
        for d in drafts:
            if d.fidelity is not None:
                d.fidelity["label_policy_wired"] = list(wired)
        if scorer is None or len(drafts) == 1:
            d = drafts[0]
            d.info["seconds"] = round(time.perf_counter() - t0, 2)
            return d
        def score_row(d):
            try:
                rev = scorer(d)
                sc = rev["score"]
            except Exception as e:  # noqa: BLE001 - a variant that cannot be scored is not chosen
                rev, sc = {"error": f"{type(e).__name__}: {e}"}, float("inf")
            f = d.fidelity or {}
            # round 6b (dev audit, i2n_039): a planned label the router drew as a wire is not a failure (wires are
            # preferred) - only a clock that lost its labels counts
            probs = sum(len(f.get(k) or []) for k in ("gate_mismatch", "port_side_mismatch",
                                                         "ports_not_drawn_as_terminal", "port_not_at_edge",
                                                         "engine_labels")) + len(_clock_rollbacks(f))
            m_ = (rev.get("metrics") or {}) if isinstance(rev, dict) else {}
            area = float(m_.get("width") or 0) * float(m_.get("height") or 0)
            # exact score ties are broken by the smaller drawing (dev audit: ag_605 at 460x230 vs 300x230)
            beyond = int(((m_.get("routing") or {}).get("beyond_rails") or 0)) if isinstance(m_, dict) else 0
            return ((not d.verified, d.rung >= 100, probs, round(sc, 3), area), d,
                    {"compact": d.info.get("compact"), "rows": d.info.get("rows", False),
                     "pieces": d.info.get("pieces", True), "rrr_pick": d.info.get("rrr_pick"), "rung": d.rung,
                     "band": d.info.get("band", False), "beyond_rails": beyond,
                     "verified": d.verified, "fidelity_problems": probs, "score": sc, "area": area,
                     "seconds": d.info.get("seconds")})
        rows = [score_row(d) for d in drafts]
        # round 6b v3 (blind audit: wires looped around the drawing): when a variant runs wires beyond the rails, the
        # same specs are routed again with the outer-band cost (realize._outer_band) and the house review chooses
        if getattr(self.cfg, "outer_band", True) and any(r[2]["beyond_rails"] for r in rows):
            rows += [score_row(draw({**sp, "band": True})) for sp in specs]
        best = min(rows, key=lambda r: r[0])
        d = best[1]
        d.info["variants"] = [r[2] for r in rows]
        d.info["seconds"] = round(time.perf_counter() - t0, 2)
        return d

    RRR_VARIANT_COMPACT = True      # the trade-off pick is drawn for the compact variant only (runtime: dev set)

    def _draw_variant(self, plan, heuristic_gates: bool, compact: bool, pieces: bool = True,
                      rows: bool = False, rrr_pick: str = "fewest", band: bool = False) -> Draft:
        import n2s.place as P
        from n2s.netlist import is_ground, is_supply, rail_context
        from n2s.realize import realize
        from probe.m3.drawing import PITCH_LADDER, _patched, measure, verify

        from .plan import compile_placement
        t0 = time.perf_counter()
        ctx, cfg = self.ctx, self.cfg
        pl = compile_placement(plan, ctx)
        pl.sym_pairs = [tuple(p) for p in plan.pairs if p[0] in pl.col and p[1] in pl.col]
        if heuristic_gates:
            fixed = dict(pl.flipH)
            pairs = [[p] for p in plan.pairs if p[0] in pl.col and p[1] in pl.col]
            with ctx.rails_ctx():
                P._choose_orientations(ctx.c, pl, ctx.st, pairs)
            pl.flipH.update(fixed)
        sides = {n: ("L" if s == "left" else "R") for n, s in plan.ports.items() if s in ("left", "right")}
        labels = frozenset(plan.labels)
        from n2s.config import profile
        rep = {"label_port": "keep", "port_bar": True, "compact": bool(compact),
               **({} if pieces else {"label_pieces": False}), **({"compact_rows": True} if rows and compact else {}),
               **({"outer_band": True} if band else {}),
               **{k: False for k in ("port_edge_auto", "label_port_edge", "port_band_pitch", "label_pieces",
                                     "port_anchor_mirror", "port_lead_level", "junction_gap", "rrr_variant",
                                     "passive_hang", "bulk_strap", "bulk_labels", "bulk_exit", "bjt_sub3",
                                     "rail_pin_join", "bulk_default", "declared_pins", "port_standalone", "outer_band")
                  if getattr(self.cfg, k, True) is False}}
        ecfgs = [profile("r3").replace(containers="off", representation={**rep, "rail_glyph_first": True}),
                 profile("r3").replace(containers="off", representation=rep)]
        ecfg = ecfgs[1]
        route_kw = {"rrr_iters": int(getattr(cfg, "rrr_iters", 4))}
        if rrr_pick != "fewest":                   # round 6b: the rip-up round kept (route.route_all rrr_pick)
            route_kw["rrr_pick"] = rrr_pick
        sch = text = None
        ok, rung = False, 0
        import n2s.realize as RZ
        RZ.SYMBOL_OVERRIDE.clear()
        RZ.SYMBOL_OVERRIDE.update({d: ("switch_h" if e.get("orient") == "h" else "switch")
                                   for d, e in plan.devices.items() if e.get("symbol") == "switch"})
        ladder = list(PITCH_LADDER)
        sp = getattr(plan, "spacing", "normal")
        if sp == "compact":
            ladder = [(140, 110), (150, 120)] + ladder
        elif sp == "wide":
            ladder = ladder[1:] + ladder[:1]
        failures = []
        stopped = None              # (sch, text, rung) of the rung where the ladder stopped (pitch-independent)
        with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(cfg):
            for k, pitch in enumerate(ladder):
                geo, rung_stop = False, None
                for ec in ecfgs:                   # round 6b: rail glyph first, then the round-6 rail rule
                    sch = realize(ctx.c, pl, ctx.st, label_nets=set(labels), pitch=pitch, route_kw=route_kw, cfg=ec,
                                  port_sides=sides)
                    sch.meta.update(writer="object", profile="r3")
                    ok, text = verify(ctx, sch, self.gate)
                    rung = k
                    if ok:
                        break
                    failures.append({**_rung_failure(k, pitch, sch),
                                     "rail_glyph_first": ec.representation.rail_glyph_first})
                    geo = geo or failures[-1]["geometric"]
                    if not failures[-1]["geometric"] and rung_stop is None:
                        rung_stop = (sch, text, k)
                if ok:
                    break
                if not geo and rung_stop is not None:
                    # every variant of THIS rung failed for a reason a wider pitch cannot cure: stop climbing (the
                    # issue is reported; if nothing below certifies either, the drawing stays small)
                    stopped = rung_stop
                    failures[-1]["pitch_independent"] = True
                    break
            engine_labels = []
            if not ok:
                # round 6b: before labelling EVERY signal net, label only the nets the router could not complete at
                # any rung (house rule L3: the all-label fallback is a failure of the plan, not a drawing)
                failed = sorted({n for f in failures for n in f.get("route_failed", [])
                                 if n in set(ctx.c.nets()) and not (is_ground(n) or is_supply(n))} - set(labels))
                if failed:
                    for k, pitch in enumerate((PITCH_LADDER[0], PITCH_LADDER[-1])):
                        sch2 = realize(ctx.c, pl, ctx.st, label_nets=set(labels) | set(failed), pitch=pitch,
                                       route_kw=route_kw, cfg=ecfg, port_sides=sides)
                        sch2.meta.update(writer="object", profile="r3")
                        ok2, text2 = verify(ctx, sch2, self.gate)
                        if ok2:
                            sch, text, ok, rung, engine_labels = sch2, text2, True, 50 + k, failed
                            break
            if not ok:
                # the all-label fallback runs whenever nothing certified, also after a pitch-independent stop (a
                # failure independent of the pitch is not independent of labels: rail labels can cure rail issues)
                all_nets = {n for n in ctx.c.nets() if not (is_ground(n) or is_supply(n))}
                # round 6b: a drawing whose signal nets are all labels needs no routing channels - smallest pitch first
                for k, (rl, pitch) in enumerate(((False, PITCH_LADDER[0]), (False, PITCH_LADDER[-1]),
                                                 (True, PITCH_LADDER[-1]))):
                    sch2 = realize(ctx.c, pl, ctx.st, label_nets=all_nets, pitch=pitch, rail_labels=rl,
                                   route_kw=route_kw, cfg=ecfg, port_sides=sides)
                    sch2.meta.update(writer="object", profile="r3")
                    ok2, text2 = verify(ctx, sch2, self.gate)
                    if ok2:
                        sch, text, ok, rung = sch2, text2, True, 100 + (1 if rl else 0)
                        break
            if not ok and stopped is not None:
                # nothing certifies and the ladder stopped on a pitch-independent rung: deliver that small drawing
                # (uncertified; the issue goes to the record) instead of the widest all-label attempt
                sch, text, rung = stopped
        RZ.SYMBOL_OVERRIDE.clear()
        labels = frozenset(set(labels) | set(engine_labels))
        m = measure(ctx, sch, text, ok, rung, labels, cfg)
        d = Draft(sch=sch, pl=pl, labels=labels, port_sides=sides, verified=ok, rung=rung, source=plan.source or "plan",
                  metrics={k: v for k, v in m.items() if isinstance(v, (int, float, str, bool, type(None)))})
        d.fidelity = fidelity(plan, d, ctx.c)
        d.fidelity["engine_labels"] = engine_labels   # nets the engine drew as labels because they could not be routed
        if engine_labels:
            d.fidelity["honoured"] = d.fidelity["honoured_wires_ok"] = False
        d.info["compact"] = bool(compact)
        d.info["pieces"] = bool(pieces)
        d.info["rows"] = bool(rows and compact)
        d.info["rrr_pick"] = rrr_pick
        d.info["band"] = bool(band)
        d.info["rung_failures"] = failures         # round 6b: why each smaller rung was not certified
        d.info["seconds"] = round(time.perf_counter() - t0, 2)
        return d

    # ------------------------------------------------------------------------------------------ presentation
    def present(self, draft: Draft, names: bool = True):
        """Production display copy (n2s.junctions.write_presentation): common-source bus cleanup, junction dots,
        node names. Returns (schematic, report); on failure the routed drawing itself."""
        import tempfile

        from n2s.drawio import read_drawio
        from n2s.junctions import write_presentation
        check = None
        if self.gate == "bbstrict":                 # black boxes: the engine's own gate, before and after
            from n2s.netlist import rail_context
            from probe.m3.drawing import _patched, verify

            def check(s):
                with rail_context(self.ctx.rm.supply, self.ctx.rm.ground), _patched(self.cfg):
                    return verify(self.ctx, s, "bbstrict")[0]
        try:
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / "p.drawio"
                rep = write_presentation(self.c, draft.sch, out, names=names, check=check)
                sch = read_drawio(out.read_text(encoding="utf-8"), self.cid)
            # draw.io stores a symbol by name only: cell / black-box symbols (not in LIB) come back without their
            # body and pin map -> restore them from the drawing they were written from (same instance ids)
            from n2s.symbols import LIB
            for iid, inst in sch.insts.items():
                orig = draft.sch.insts.get(iid)
                if orig is not None and inst.sym.name == orig.sym.name and orig.sym.name not in LIB:
                    inst.sym, inst.pin_map = orig.sym, dict(orig.pin_map)
            return sch, {"ok": True, **{k: v for k, v in rep.items() if isinstance(v, (int, float, str, bool))}}
        except Exception as e:  # noqa: BLE001 - recorded
            return draft.sch, {"ok": False, "error": f"{type(e).__name__}: {e}"}


# certificate error codes a wider pitch cannot cure (the drawing's TEXT or its interface/rail names, not its geometry);
# a rung stops the pitch ladder only when it failed with these alone (_rung_failure)
PITCH_INDEPENDENT = frozenset({"RailMissing", "CardMismatch", "VisibleTextMismatch", "StaleValue"})


def _rung_failure(k, pitch, sch) -> dict:
    """Why a pitch rung was not certified (round 6b diagnostics): the certificate's issue codes and misbound names,
    the engine's own routing leftovers."""
    ev = (sch.meta or {}).get("production_verdict") or {}
    out = {"rung": k, "pitch": list(pitch) if pitch else None,
           "issues": [i.get("code") for i in (ev.get("issue_details") or [])][:8] if isinstance(ev, dict) else [],
           "exact_topo": ev.get("exact_topo") if isinstance(ev, dict) else None,
           "exact_bound": ev.get("exact_bound") if isinstance(ev, dict) else None,
           "route_failed": sorted(map(str, (sch.meta or {}).get("route_failed_nets", []) or []))[:8],
           "label_rollbacks": sorted((sch.meta or {}).get("label_rollbacks", []) or [])[:8],
           "unresolved": sorted(map(str, (sch.meta or {}).get("unresolved", []) or []))[:8]}
    # round 6b (dev audit: sc_cmfb and the cdb_wl cell delivered at the widest pitch for a certificate issue a wider
    # pitch cannot cure). Judged POSITIVELY (review round 6b): a failure is pitch-independent only when the verifier
    # ran (a structural strict / bbstrict gate gives no verdict), topology and binding are exact, routing left nothing
    # undone, every port got its name, and every error code is in PITCH_INDEPENDENT (all codes, not the capped list:
    # a lint error such as UnattachedPin climbs). Anything else is GEOMETRIC and climbs the ladder as in round 6.
    errs = {i.get("code") for i in (ev.get("issue_details") or []) if isinstance(i, dict)
            and i.get("severity", "error") == "error"} if isinstance(ev, dict) else set()
    indep = bool(isinstance(ev, dict) and ev and ev.get("exact_topo") is True and ev.get("exact_bound") is True
                 and not (out["route_failed"] or out["label_rollbacks"] or out["unresolved"]
                          or (sch.meta or {}).get("unnamed_ports"))
                 and errs and errs <= PITCH_INDEPENDENT)
    out["geometric"] = not indep
    return out


def _mirror_pl(pl):
    import copy
    q = copy.copy(pl)
    mx = max(pl.col.values()) if pl.col else 0
    q.col = {d: mx - c for d, c in pl.col.items()}
    q.flipH = {d: not pl.flipH.get(d, False) for d in pl.col}
    return q


def observed_port_sides(sch) -> dict:
    """Side of each drawn port terminal relative to its own pin connection ('L' = terminal left of the wire)."""
    out = {}
    for i in sch.insts.values():
        if i.role == "port" and (i.net or i.label):
            out[i.net or i.label] = "R" if i.flipH else "L"
    return out


def fidelity(plan, draft, c=None) -> dict:
    """What of the plan the drawing honours: slots (exact by construction), gate sides, label nets (rollbacks), port
    sides, pitch rung (>= 100: the engine fell back to labelling every signal net). 'honoured' is the round-6 measure;
    'honoured_wires_ok' (round 6b) counts only clock rollbacks (the variant ranking's view)."""
    sch = draft.sch
    gates_req = {d: e["gate"] for d, e in plan.devices.items() if "gate" in e}
    gates_bad = []
    for d, g in gates_req.items():
        inst = sch.insts.get(f"dev_{d}")
        if inst is None:
            continue
        actual = "right" if inst.flipH else "left"
        if actual != g:
            gates_bad.append(d)
    rollbacks = sorted(sch.meta.get("label_rollbacks", []))
    merged = sorted(sch.meta.get("label_merged", []))
    seen = observed_port_sides(sch)
    side_bad = [n for n, s in draft.port_sides.items() if n in seen and seen[n] != s]
    missing_ports = [n for n in draft.port_sides if n not in seen]
    not_edge = ports_not_at_edge(sch, draft.port_sides)
    out = {"slots": "exact", "gate_mismatch": gates_bad, "label_rollbacks": rollbacks, "label_merged": merged,
           "label_pieces": dict(sch.meta.get("label_pieces", {}) or {}), "port_side_mismatch": side_bad,
           # round 6b: bulk-only nets the engine named at their bulk pins (its own rule, not a plan label / rollback)
           "bulk_labels": sorted(sch.meta.get("bulk_labels", []) or []),
           "ports_not_drawn_as_terminal": missing_ports, "port_not_at_edge": not_edge, "rung": draft.rung,
           "fallback_labels": draft.rung >= 100}
    # round 6b review: the clocks among the rollbacks, by THE clock predicate (recognize.clock_like: name / role, or a
    # net that only drives switch gates) - recorded once, read by the variant ranking and the feedback text
    out["clock_rollbacks"] = _clock_rollbacks(out, plan, c)
    # the round-6 plan-fidelity measure: a planned label the engine rolled back to a wire counts (merged pieces are the
    # documented plan-language rule R6.2 and never counted); the audit / tables read this key
    out["honoured"] = not (gates_bad or rollbacks or side_bad or not_edge) and draft.rung < 100
    # round 6b relaxed view (dev audit, i2n_039): only a clock that lost its labels counts among rollbacks - the
    # variant ranking in draw_plan uses this view; it is recorded separately, never under 'honoured'
    out["honoured_wires_ok"] = not (gates_bad or out["clock_rollbacks"] or side_bad or not_edge) and draft.rung < 100
    return out


def _switch_devs(plan) -> set:
    return {d for d, e in (getattr(plan, "devices", None) or {}).items() if e.get("symbol") == "switch"}


# round 6b (designer label convention, dev official drawings): the 22 dev references label clock / phase nets (VCLK1,
# clk, phi1), a named reference (vref2) and input ports split over two halves - never an anonymous internal node
# (net4, net90, n12). An anonymous name is a generated one: net / n / node / x / nd + digits, '#'-prefixed or
# netlister-mangled names.
_ANON_NET = re.compile(r"^(?:net|n|node|nd|x|int|_net|nt)?[_#]?\d+[a-z]?$|^#|^_", re.I)


def designer_label_ok(net: str, c=None, plan=None) -> bool:
    """A net a designer would draw by name labels (round 6b label convention): a clock / phase net (recognize.clock_like
    with the plan's switch-drawn devices), a declared port of the cell (split port stubs), or a NAMED internal net
    (a reference / bias line such as vref2, vb1); an anonymous internal node stays a wire."""
    from n2s.recognize import clock_like
    if clock_like(net, c, None, _switch_devs(plan) if plan is not None else set()):
        return True
    if c is not None and net in set(getattr(c, "ports", None) or []):
        return True
    return not _ANON_NET.match(str(net))


def policy_labels(plan, c=None) -> tuple:
    """(kept, wired): the plan's label nets split by the designer label convention (designer_label_ok)."""
    kept, wired = [], []
    for n in (getattr(plan, "labels", None) or []):
        (kept if designer_label_ok(n, c, plan) else wired).append(n)
    return kept, wired


def _non_clock_labels(plan, c=None) -> list:
    from n2s.recognize import clock_like
    sw = _switch_devs(plan)
    return [n for n in (getattr(plan, "labels", None) or []) if not clock_like(n, c, None, sw)]


def _clock_rollbacks(f: dict, plan=None, c=None) -> list:
    """Clocks among a fidelity record's label rollbacks (recognize.clock_like, the engine's and checker's predicate);
    a record that already carries 'clock_rollbacks' is read as is."""
    if "clock_rollbacks" in f:
        return list(f["clock_rollbacks"])
    from n2s.recognize import clock_like
    sw = _switch_devs(plan) if plan is not None else set()
    return [n for n in (f.get("label_rollbacks") or []) if clock_like(n, c, None, sw)]


def ports_not_at_edge(sch, port_sides) -> list:
    """Round 6b: ports the plan put on the left/right whose terminal is not beyond every device body and device text
    on that side (the engine falls back to a terminal beside the net when the edge is blocked)."""
    from n2s.realize import _label_box
    devs = [i for i in sch.insts.values() if i.role == "device"]
    if not devs:
        return []
    boxes = [(i.x, i.y, i.x + i.sym.w, i.y + i.sym.h) for i in devs] + [b for b in map(_label_box, devs) if b]
    out = []
    for i in sch.insts.values():
        net = i.net or i.label
        if i.role != "port" or net not in port_sides:
            continue
        px, py = i.pin_xy("t")
        # the outer contour at the port's height (as realize._place_port_edge): nothing further out within +-60
        near = [b for b in boxes if b[1] < py + 60 and b[3] > py - 60]
        if (port_sides[net] == "L" and any(b[0] < px - 1 for b in near)) or \
                (port_sides[net] == "R" and any(b[2] > px + 1 for b in near)):
            out.append(net)
    return sorted(set(out))


__all__ = ["Engine", "Draft", "fidelity", "observed_port_sides"]
