from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import time
import traceback

from n2s.drawio import read_drawio,to_drawio
from n2s.intent import axis_halves
from n2s.junctions import write_presentation
from n2s.netlist import parse_top
from n2s.reverify import reverify
from probe.m3.designer_search import DesignerPool,compile_intent,vertical_stage_relations,_conv_wanted
from probe.m3.place import make_state
from probe.m3.search import Evaluator
from probe.m3.unique_search import UniqueBudget,arrangement_input_key
from r4_run_designer import build_arm
from verify_align_ngspice import verify_saved_drawing,required_structural_checks_passed
import cairosvg

OUT=Path(__file__).resolve().parent
RUN=OUT/'a108_dual_first_candidate';RUN.mkdir(exist_ok=False)
freeze=json.loads((OUT/'A106_DUAL_FREEZE.json').read_text())
preflight=json.loads((OUT/'A108_PREFLIGHT.json').read_text());assert preflight['passed']
source=Path(freeze['source_path']);expect=json.loads(Path(freeze['expectations_path']).read_text())
assert sha256(source.read_bytes()).hexdigest()==freeze['source_sha256']
code_hashes=preflight['code_sha256']
assert all(sha256((Path('/workspace/Netlist2Schematic')/f).read_bytes()).hexdigest()==h for f,h in code_hashes.items())
protocol={'source_sha256':freeze['source_sha256'],'code_sha256':code_hashes,
 'exposure_status':'Development follow-up on already exposed unchanged A106 control; not new heldout transfer evidence.',
 'candidate':'first_compiled_intent_once','seed':0,'max_attempts':1,'target_unique':1,
 'max_generation_seconds':180,'routing_heuristic':'bbox','post_selection_body_redraw':False,
 'forbid_additional_candidate_seed_source_or_expectation_tuning':True}
(RUN/'PROTOCOL.json').write_text(json.dumps(protocol,indent=2)+'\n')
c=parse_top(source.read_text(),name=expect['top'],top=expect['top'],profile='r3',dialect='spice')
ctx,cfg,it,options=build_arm({'id':'exposed_dual','circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True)
cfg=replace(cfg,tree_heuristic='bbox');comp=compile_intent(ctx,it);first=comp['arrangements'][0]
assert first.source=='intent_flat'
if cfg.branch_cols:ctx._r7_vrel=vertical_stage_relations(ctx,it)
if cfg.keep_halves:ctx._r7_halves=axis_halves(it,ctx.c)
budget=UniqueBudget(target=1,max_attempts=1,max_seconds=180)
pool=DesignerPool(ctx,cfg,Evaluator(),'exposed_dual',budget,it,comp['direction'])
pool.selection='review_wired';pool.conventions='r5';ctx._draw_deadline=pool.t0+180
started=time.perf_counter()
r={'protocol':protocol,'complete_stage_report':ctx._r7_complete_gain_stage_report,
 'gain_report':ctx._r7_gain_stage_report,'intent':json.loads(it.to_json()),'compile_report':comp['report'],'candidate_source':first.source}
try:
 labels=comp['labels'];conv=_conv_wanted(cfg,ctx,comp)
 candidate=pool.propose(lambda:make_state(ctx,first,comp['pairs'],0,ctx.cache,cfg,free=labels,conv=conv),
  ('arr',arrangement_input_key(first,comp['pairs'],0),tuple(sorted(labels)),'single'),labels=labels,source=first.source,stage='arr')
 r['generation_wall_seconds']=time.perf_counter()-started
 if candidate is None:raise RuntimeError('The registered single candidate produced no saved result; no retry permitted.')
 r['candidate_metrics']=candidate.m
 raw=RUN/'candidate.drawio';raw.write_text(to_drawio(candidate.ev.sch))
 r['candidate_sha256']=sha256(raw.read_bytes()).hexdigest();r['candidate_reverified']=reverify(raw.read_text(),source=c).verified
 final=RUN/'schematic.drawio'
 r['presentation']=write_presentation(c,read_drawio(raw.read_text(),scene=True),final)
 r['final_reverified']=reverify(final.read_text(),source=c).verified;r['final_sha256']=sha256(final.read_bytes()).hexdigest()
 cairosvg.svg2png(url=str(final.with_suffix('.svg')),write_to=str(final.with_suffix('.png')),output_width=2200,background_color='white')
 native=verify_saved_drawing(c,final,source_deck=source.read_text(),top=c.name,out_dir=RUN/'native')
 r['native_required_passed']=required_structural_checks_passed(native)
 r['native_summary']={k:native.get(k,{}).get('status') for k in ['drawing','native','native_artifact','structure','name_bound','ports','pin_fidelity','inferred_native_boundary']}
 r['native_pin_fidelity']=native.get('pin_fidelity');r['native_ports']=native.get('ports');r['completed']=True
except Exception as exc:
 r.update(completed=False,error=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc())
finally:
 r['actual_attempts']=pool.attempts;r['n_unique']=len(pool.cands);r['stop_reason']=pool.stop_reason
 r['total_wall_seconds']=time.perf_counter()-started
 r['source_bytes_unchanged']=sha256(source.read_bytes()).hexdigest()==freeze['source_sha256']
 r['code_bytes_unchanged']=all(sha256((Path('/workspace/Netlist2Schematic')/f).read_bytes()).hexdigest()==h for f,h in code_hashes.items())
 (RUN/'RESULT.json').write_text(json.dumps(r,indent=2,default=str)+'\n')
print(json.dumps({k:v for k,v in r.items() if k not in ['intent','complete_stage_report','gain_report','presentation','native_pin_fidelity']},indent=2,default=str))
