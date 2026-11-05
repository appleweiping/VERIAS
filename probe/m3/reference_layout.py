"""Finite, atomic reference-only column planning. No routes or score calls."""
import copy
from dataclasses import asdict

from n2s.layout_contracts import ReferenceCandidateRejected, digest, required, validate_reference_context


def signature(pl, geom, block_of):
    return digest([sorted(pl.row.items()), sorted(pl.col.items()), sorted(pl.flipH.items()),
        sorted(pl.flipV.items()), sorted((k,asdict(v)) for k,v in pl.info.items()),
        sorted((str(type(k)),str(k),v) for k,v in geom.items()), sorted(block_of.items()),
        getattr(pl,"rung_dirs",{}), getattr(pl,"align",[]), pl.n_rows, pl.n_cols])


def reject(ctx, reason, stage="grid", facts=None):
    raise ReferenceCandidateRejected(reason, stage, ctx.reference_contract.hash, facts)


def _check_members(ctx, state, pl):
    names = set(ctx.reference_contract.inventory)
    if set(pl.row) != names or set(pl.col) != names or not names <= set(pl.info):
        reject(ctx,"candidate_membership")
    if any(type(v) is not int or v < 0 for v in (*pl.row.values(), *pl.col.values())):
        reject(ctx,"invalid_integer_grid")
    if len(set(zip(pl.row.values(),(pl.col[d] for d in pl.row)))) != len(names):
        reject(ctx,"candidate_collision")
    for r in ctx.reference_contract.records:
        if len({pl.row[d] for d in (r.reference,*r.outputs)}) != 1:
            reject(ctx,"different_rows")
        if any(r.reference in p for p in state.pairs.all_pairs()) or getattr(pl,"align",None):
            reject(ctx,"candidate_pair_or_alignment_conflict")
        if r.reference in getattr(pl,"rung_dirs",{}):
            reject(ctx,"candidate_rung_conflict")


def _glyphs(ctx, pl, cfg):
    from n2s.config import profile
    from n2s.netlist import rail_context
    from n2s.realize import _Rails, _bulk_on_pins
    from n2s.symbols import LIB
    from .drawing import _patched
    ecfg=profile("r3"); names={d for r in ctx.reference_contract.records
        for d in (r.reference,*r.outputs,*(d for h in r.hosts for d in h))}
    variants=[]
    with rail_context(ctx.rm.supply,ctx.rm.ground), _patched(cfg):
        from n2s import realize as rz
        rails=_Rails(ctx.c,ecfg); bulk=_bulk_on_pins(ctx.c)
        for labels in (False,True):
            for body in {bool(cfg.body_source),bool(cfg.body_source or cfg.body_final)}:
                shapes={}
                for name in names:
                    d=ctx.by[name];info=pl.info[name]
                    sym,pm=rz.choose_symbol(d,info,rails.r2,bulk_rule=ecfg.bulk_rule,
                        planned=rails.planned(ctx.c,labels),bulk_on_pin=d.pins.get("b") in bulk,
                        switch=cfg.glyphs,body_source=body)
                    if (sym.name not in {k+s for k in ("nmos","pmos") for s in ("3","4","_lt3")}
                            or sym is not LIB.get(sym.name) or (sym.w,sym.h)!=(40,60)
                            or not info.vertical or pm.get("g")!="g"
                            or {pm.get("d"),pm.get("s")}!={"d","s"}):
                        reject(ctx,"unresolved_realized_glyph")
                    shapes[name]=(sym,pm.get("d")=="s")
                variants.append(shapes)
    return variants


def _positions(ctx,pl,shapes):
    from .drawing import PITCH_LADDER
    px=min(x for x,y in PITCH_LADDER);py=min(y for x,y in PITCH_LADDER)
    out={}
    for d,(sym,fv) in shapes.items():
        # realize centers its 40px MOS glyph on each column; common offset cancels.
        x=pl.col[d]*px-(0 if pl.flipH.get(d) else sym.w);y=pl.row[d]*py
        out[d] = {"body":(x,y,x+sym.w,y+sym.h),"pins":{
            r:sym.pin(r,x,y,bool(pl.flipH.get(d)),fv) for r in ("d","g","s")}}
    return out


def guard_reference_grid(ctx,state,pl,geom,block_of,cfg,stage="post_bridge"):
    if not required(ctx):
        return None
    validate_reference_context(ctx);_check_members(ctx,state,pl)
    from n2s.route import G
    for shapes in _glyphs(ctx,pl,cfg):
        p=_positions(ctx,pl,shapes)
        for r in ctx.reference_contract.records:
            ref=p[r.reference];targets=set(r.outputs)|{d for h in r.hosts for d in h}
            if any(p[d]["body"][0]-ref["body"][2]<G for d in targets):
                reject(ctx,"reference_not_left_with_clearance",stage)
            gy=ref["pins"]["g"][1]
            if any(p[d]["pins"]["g"][1]!=gy for d in r.outputs):
                reject(ctx,"different_rows",stage)
            ranks=dict(r.ranks)
            near=min(r.outputs,key=lambda d:(abs(p[d]["pins"]["g"][0]-ref["pins"]["g"][0]),ranks[d]))
            if not(ref["pins"]["g"][0]>ref["pins"]["d"][0] and
                   p[near]["pins"]["g"][0]<p[near]["pins"]["d"][0]):
                reject(ctx,"orientation_conflict",stage)
    binding=(ctx.reference_contract.hash,digest(vars(cfg)),signature(pl,geom,block_of))
    pl._reference_layout_binding=binding
    pl.reference_layout_report={"status":"grid_pass","contract_hash":binding[0],"configuration_hash":binding[1],"geometry_hash":binding[2]}
    return pl.reference_layout_report


def plan_reference_layout(ctx,state,pl,geom,block_of,cfg):
    if not required(ctx):
        return pl,geom,block_of
    validate_reference_context(ctx)
    previous=getattr(pl,"_reference_layout_binding",None)
    if previous:
        if previous != (ctx.reference_contract.hash,digest(vars(cfg)),signature(pl,geom,block_of)):
            reject(ctx,"stale_geometry_binding")
        return pl,geom,block_of
    _check_members(ctx,state,pl);_glyphs(ctx,pl,cfg)
    result=copy.deepcopy(pl);bounds=copy.deepcopy(geom);groups=dict(block_of)
    records=ctx.reference_contract.records;before={d:(pl.row[d],pl.col[d]) for d in pl.row}
    prefix=0
    for r in records:
        targets=set(r.outputs)|{d for h in r.hosts for d in h}
        left=min(result.col[d] for d in targets)
        if result.col[r.reference] < left:
            continue
        occupied={result.col[d] for d in result.col if d!=r.reference and result.row[d]==result.row[r.reference]}
        free=[col for col in range(left) if col not in occupied]
        if free:
            result.col[r.reference]=max(free)
        else:
            result.col={d:col+1 for d,col in result.col.items()}
            result.col[r.reference]=0;prefix+=1
    result.n_cols=max(result.col.values())+1
    for b in bounds:
        ds=[d for d,g in groups.items() if type(g) is type(b) and g==b]
        if ds: bounds[b]=(min(result.col[d] for d in ds),max(result.col[d] for d in ds))
    # Every non-reference translation must be identical; no hidden compaction.
    refs={r.reference for r in records}
    if any(result.col[d]-pl.col[d]!=prefix or result.row[d]!=pl.row[d] for d in pl.row if d not in refs):
        reject(ctx,"nonreference_displacement")
    result.reference_layout_plan={"contract_hash":ctx.reference_contract.hash,
        "prefix_columns":prefix,"before":before,"after":{d:(result.row[d],result.col[d]) for d in result.row}}
    return result,bounds,groups
