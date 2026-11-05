"""Source-only independent symbol selection/offset probe. No routing or candidate search."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from itertools import product
import hashlib,json,sys
sys.path.insert(0,'tests/round7')
from test_gain_drain_side_bridge import context
from test_compensation_bridge import slots
from test_single_ended_gain_stage import circuit
from test_complete_gain_stage import dual
from probe.m3.place import compensation_bridge
from probe.m3.drawing import _patched,PITCH_LADDER
from n2s.config import profile
from n2s.netlist import rail_context
from n2s.realize import _Rails,_bulk_on_pins
import n2s.realize as rz
from n2s.schematic import Inst

source_sha_before=hashlib.sha256(Path("probe/m3/place.py").read_bytes()).hexdigest()
cases=[];mismatches=[];ineq_errors=[]
for dual_case,bulk4,body_source,body_final,flip_h,reflected in product((False,True),repeat=6):
    ctx,cfg,_,_=context(dual() if dual_case else circuit())
    cfg=replace(cfg,bulk4=bulk4,body_source=body_source,body_final=body_final)
    pl,geom,groups=slots(ctx)
    proof=ctx._r7_gain_stage_report
    gain,load=proof['gain'],proof['load']
    pl.flipH=dict.fromkeys(pl.row,flip_h)
    if reflected:
        pl.row[gain],pl.row[load]=pl.row[load],pl.row[gain]
        for d in (gain,load):
            pl.info[d].upper,pl.info[d].lower=pl.info[d].lower,pl.info[d].upper
            pl.flipV[d]=True
    out,_,_=compensation_bridge(ctx,pl,geom,groups,cfg=cfg)
    assert out.compensation_bridge_report['applied'],out.compensation_bridge_report
    report=out.compensation_bridge_report;path=report['path']
    ident=dict(dual=dual_case,bulk4=bulk4,body_source=body_source,body_final=body_final,flip_h=flip_h,reflected=reflected)
    count=0
    for rl,bs in product((False,True),sorted({body_source,body_source or body_final})):
        rcfg=replace(cfg,body_source=bs)
        ecfg=profile('r3');rs=_Rails(ctx.c,ecfg);onpins=_bulk_on_pins(ctx.c)
        physical={}
        with rail_context(ctx.rm.supply,ctx.rm.ground),_patched(rcfg):
            for d in (gain,load,*path):
                dev=ctx.by[d]
                sym,pm=rz.choose_symbol(dev,out.info[d],rs.r2,bulk_rule=ecfg.bulk_rule,
                    planned=rs.planned(ctx.c,rl),bulk_on_pin=dev.pins.get('b') in onpins,
                    switch=cfg.glyphs,body_source=bs,rung=d in path)
                fh=bool(out.flipH.get(d));fv=False
                if pm.get('d')=='s':fv=True
                pm={r:r for r in pm}
                inst=Inst('dev_'+d,sym,0,20 if d in path else 0,flipH=fh,flipV=fv,pin_map=pm,role='device',dev=d)
                physical[d]={r:inst.pin_xy(r)[1] for r in pm}
                pred=report['drain_side']['glyphs'][f'rail_labels={rl},body_source={False if bulk4 else bs}'][d]
                if pred['symbol']!=sym.name or any(pred['row_y_offsets'].get(r)!=physical[d][r] for r in pred['row_y_offsets']):
                    mismatches.append({**ident,'rail_labels':rl,'variant_body_source':bs,'device':d,'reported_symbol':pred['symbol'],'actual_symbol':sym.name,'offsets_identical':all(pred['row_y_offsets'].get(r)==physical[d][r] for r in pred['row_y_offsets'])})
        # More than samples: for every row-interior placement these affine gaps
        # have positive slope for any PY>=140 and any nondecreasing row shift.
        for _,py in PITCH_LADDER:
            for dy in (0,10,py,10000):
                for row_shift in (lambda r:0,lambda r:r*r*20,lambda r:10000 if r>=2 else 0):
                    yy=lambda d,r:out.row[d]*(py+dy)+row_shift(out.row[d])+physical[d][r]
                    gd,gg,ld=yy(gain,'d'),yy(gain,'g'),yy(load,'d')
                    low,high=sorted((gd,ld))
                    for d in path:
                        for r in ('p','n'):
                            y=yy(d,r)
                            if not (low+10<=y<=high-10 and (y-gg)*(gd-gg)>0):
                                ineq_errors.append({**ident,'device':d,'role':r,'py':py,'dy':dy})
                            count+=1
    cases.append({**ident,'inequalities_checked':count})
result={'scope':'pure source-only; standard symbol selection, physical offsets, all 64 configuration/reflection combinations; no draw/realize routing or candidate search',
 'source_sha256':source_sha_before,
 'source_sha_after':hashlib.sha256(Path('probe/m3/place.py').read_bytes()).hexdigest(),
 'cases':len(cases),'total_inequalities':sum(c['inequalities_checked'] for c in cases),
 'glyph_report_mismatch_count':len(mismatches),'glyph_report_mismatches':mismatches,
 'actual_inequality_errors':ineq_errors}
print(json.dumps(result,indent=2))
assert not ineq_errors
assert source_sha_before==result["source_sha_after"]
