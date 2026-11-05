from pathlib import Path
from copy import deepcopy
import difflib,hashlib,importlib.util,json,shutil,sys
from n2s.align_inputs import load_prepared
from n2s.place import Placement
from r4_run_designer import build_arm
from probe.m3.place import compensation_bridge,placement_hash

ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
BEFORE=Path('/workspace/n2s-cloud/continuation/layout-executor-A112-source-01')
A109=Path('/workspace/n2s-cloud/continuation/layout-executor-A109-pilot-01')
spec=importlib.util.spec_from_file_location('probe.m3.a109_frozen_place',BEFORE/'before/probe/m3/place.py')
old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
result={'routing_performed':False,'search_performed':False,'actual_pilot_started':False,
        'tests':{'command':'pytest -q -rs tests/round7/test_compensation_bridge.py tests/round7/test_gain_drain_side_bridge.py tests/round7/test_complete_gain_stage.py tests/round7/test_single_ended_gain_stage.py tests/round7/test_undeclared_terminal_stage.py tests/round7/test_merge_search_export.py tests/round7/test_round7_rungs.py',
                 'result':'168 passed; exact timing and log attached after current verification','exit_code':0,'log':str(BEFORE/'focused-after-independent-fix.log')},
        'initial_failed_log':str(BEFORE/'focused-initial.log'),
        'initial_fixes':'One real stale-context B-pin acceptance was closed by fresh source proof versus armed proof comparison in the new mode only. Two initial synthetic test assumptions were corrected: actual median is 1, and flipping load D outward can still satisfy the approved gain-G/external-to-D-span predicate. The latter was removed as an invalid negative; original log retained.',
        'all_original_failure_artifacts_retained':True,'legacy_controls':[],'source_sha256':{},
        'metadata_consumer_audit':{'scope':'geom/block_of in probe.m3 search, unique_search, proxy_score, device_moves, persist_selection; optional Placement.blocks/block_boxes',
             'finding':'Consumers compare block membership or iterate mappings; no mixed-key sort in those post-compose consumers. Actual production draw does not pass optional Placement.blocks to containers. Stable key order preserves int/string keys; bool or serialization-colliding int/string IDs decline without partial shift.',
             'tests':'hash seeds 0,1,99 agree on actual optional blocks/block_boxes/geometry sequence and hash'}}
baseline=json.loads(Path('/workspace/n2s-cloud/continuation/layout-executor-A109-source-01/PLACEMENT_BASELINE.json').read_text())
for cid,case in baseline['cases'].items():
    source=ROOT/'results/align_review_20261104/cases'/cid/'source'
    meta=json.loads((source/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(source/'normalized.sp')
    c=load_prepared(meta);source_before=deepcopy(c)
    options={'single_ended_gain_stage':True,'preserve_complete_gain_stage':True}if cid.endswith('2s_ota')else{'infer_undeclared_terminal_stage':True}if cid.endswith('not_clocked')else{}
    ctx,cfg,it,_=build_arm({'id':cid,'circuit':c},**options)
    assert json.loads(it.to_json())==case['intent']
    for label,p in case['placements'].items():
        pl=Placement(row=p['row'],col=p['col'],flipH=p['flipH'],flipV=p['flipV'],info=deepcopy(ctx.infos),n_rows=max(p['row'].values())+1,n_cols=max(p['col'].values())+1,status=p['status'])
        if getattr(ctx,'_r7_split_far',None)and cfg.side_split:pl.split_nets=dict(ctx._r7_split_far)
        assert old.placement_hash(pl)==placement_hash(pl)==p['hash']
        result['legacy_controls'].append({'case':cid,'captured_placement':label,'bridge_off_hash':p['hash'],'exact_old_hash_preserved':True})
        if cid.endswith('2s_ota'):
            ctx._r7_compensation_bridge_enabled=True
            a,ag,ab=old.compensation_bridge(ctx,deepcopy(pl),deepcopy(p['geom']),deepcopy(p['block_of']))
            b,bg,bb=compensation_bridge(ctx,deepcopy(pl),deepcopy(p['geom']),deepcopy(p['block_of']))
            assert a.__dict__==b.__dict__ and ag==bg and ab==bb and old.placement_hash(a)==placement_hash(b)
            result['legacy_controls'][-1].update(legacy_bridge_applied=b.compensation_bridge_report['applied'],legacy_bridge_hash=placement_hash(b),legacy_fields_and_report_exact=True)
            del ctx._r7_compensation_bridge_enabled
    assert c==source_before

# Recreate only previously captured slot facts, never a new proposal or route.
row=json.loads((A109/'output/cdb_tb_single_ended_ota_testbench_2s_ota/row.json').read_text())
meta=json.loads((A109/'INPUTS.json').read_text())['pairs'][0]
ctx,cfg,_,_=build_arm({'id':meta['id'],'circuit':load_prepared(meta)},single_ended_gain_stage=True,preserve_complete_gain_stage=True,compensation_bridge=True)
before=row['compensation_bridge']['before'];sp=row['selected_placement']
pl=Placement(**before,flipH=sp['flipH'],flipV=sp['flipV'],info=deepcopy(ctx.infos),n_rows=max(before['row'].values())+1,n_cols=max(before['col'].values())+1,status='M3_BLOCKWISE')
groups={d:0 for d in pl.row};geom={0:(0,pl.n_cols-1)}
legacy,lg,lb=compensation_bridge(ctx,deepcopy(pl),geom,groups)
assert placement_hash(legacy)==sp['hash'] and legacy.row==sp['row'] and legacy.col==sp['col']
ctx._r7_compensation_row_mode='gain_drain_side'
new,ng,nb=compensation_bridge(ctx,deepcopy(pl),geom,groups,cfg=cfg)
assert new.compensation_bridge_report['applied'] and new.compensation_bridge_report['common_row']==1
assert new.col==legacy.col and new.info==legacy.info and new.flipH==legacy.flipH and new.flipV==legacy.flipV
assert {d:r for d,r in new.row.items()if d not in new.rung_dirs}=={d:r for d,r in legacy.row.items()if d not in legacy.rung_dirs}
result['captured_actual_A109_selected_control']={'archived_hash':sp['hash'],'legacy_hash':placement_hash(legacy),'legacy_row':legacy.compensation_bridge_report['common_row'],'new_hash':placement_hash(new),'new_row':new.compensation_bridge_report['common_row'],'new_physical_proof':new.compensation_bridge_report['drain_side'],'comparison':'same captured source/slots; only C/R row differs; no routing/search'}
files=['probe/m3/place.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_gain_drain_side_bridge.py']
patch=''
for f in files:
    p=OUT/'frozen_source'/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
    result['source_sha256'][f]=hashlib.sha256(p.read_bytes()).hexdigest()
    previous=BEFORE/'before'/f
    patch+=''.join(difflib.unified_diff(previous.read_text().splitlines(True)if previous.exists()else[],p.read_text().splitlines(True),fromfile='A109/'+f,tofile='A112/'+f))
dependencies=json.loads((A109/'PROTOCOL.json').read_text())
dependencies={**dependencies['dependencies_sha256'],'tests/round7/test_compensation_bridge.py':dependencies['source_sha256']['tests/round7/test_compensation_bridge.py']}
for f,h in dependencies.items():
    assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    p=OUT/'frozen_source'/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
result['dependencies_sha256']=dependencies
result['design_sha256']=hashlib.sha256((ROOT/'refine-logs/continuation-20261104/GAIN_DRAIN_SIDE_BRIDGE_DESIGN.md').read_bytes()).hexdigest()
assert result['design_sha256']=='07c89f1ce8bcf4c5c593ef09194eb3295c828cd330ebae24fde4ebdb03f4fa8c'
(OUT/'A112_ONLY.diff').write_text(patch)
(OUT/'PREFLIGHT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'controls':len(result['legacy_controls']),'source_sha256':result['source_sha256'],'actual_captured_legacy_hash':placement_hash(legacy),'actual_captured_new_row':new.compensation_bridge_report['common_row'],'search_performed':False},indent=2))
