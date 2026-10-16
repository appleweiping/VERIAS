"""Independent bug replay: frozen runtime plus exactly one search pre-filter patch; no API."""
import argparse, concurrent.futures, hashlib, importlib.util, json, os, sys, time
from pathlib import Path
BASE=Path('/media/lenovo/data2/netlist2schematic/r3/codex_20261015')
OUT=BASE/'soft_dedup_replay'; TREE=OUT/'runtime'; SOURCE=BASE/'align_deepseek_v2'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def job(method):
 sys.path[:0]=[str(TREE),str(TREE/'src')]
 spec=importlib.util.spec_from_file_location('replay_runner',TREE/'scripts/run_align_deepseek.py'); runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
 from n2s.search import run_arrangement
 import probe.m3.search as engine
 calls=[]; original=engine.make_state
 def traced(ctx,a,pairs,seed,*args,**kw):
  row={'arr_key':a.key(),'source':a.source,'seed':seed,'hard_hash':pairs.hard_hash(),'soft_hash':pairs.soft_hash(),'edits':list(pairs.edits)}
  calls.append(row)
  try: return original(ctx,a,pairs,seed,*args,**kw)
  except Exception as e: row['error']=str(e);raise
 engine.make_state=traced
 cid='al_high_speed_comparator';m=json.loads((SOURCE/'manifest.json').read_text());entry=next(x for x in m['items'] if x['id']==cid)
 item=runner.checked_item(entry,SOURCE/'inputs');plan=json.loads((SOURCE/'plans'/f'{cid}.json').read_text())
 stem=OUT/'artifacts'/f'{cid}__{method}__s0';t0=time.monotonic()
 try:
  row=run_arrangement(item,method=method,seed_block=0,plan_record=plan,artifact_stem=stem)
  row.update(id=cid,method=method,seed_block=0,wall_total=time.monotonic()-t0,classification='Post-freeze bug reproduction; excluded from primary benchmark',api_calls_this_replay=0,plan_sha256=sha(SOURCE/'plans'/f'{cid}.json'))
 except Exception as e: row={'id':cid,'method':method,'error':str(e)}
 stem.with_suffix('.make_state.json').write_text(json.dumps(calls,indent=2))
 stem.with_suffix('.json').write_text(json.dumps(row,indent=2));return row
if __name__=='__main__':
 OUT.mkdir(exist_ok=True);(OUT/'artifacts').mkdir(exist_ok=True)
 before=BASE/'tree/probe/m3/search.py';after=TREE/'probe/m3/search.py'
 assert sha(after)=='181991f2381d653c0965b05a3fd9d8fb65eaf77f7830dc5e4e4a3835c37ecc3c'
 diff={str(p.relative_to(TREE)):{'frozen':sha(before),'replay':sha(p)} for p in [after]}
 (OUT/'provenance.json').write_text(json.dumps({'frozen_archive_sha256':sha(SOURCE/'frozen_runtime.tar.gz'),'runtime_changes':diff,'raw_source':str(SOURCE/'inputs'),'plan_source':str(SOURCE/'plans'),'freeze_scope':'Original frozen runtime + only probe/m3/search.py constraint-aware prefilter fix','workers':2,'actual_api_calls':0},indent=2))
 with concurrent.futures.ProcessPoolExecutor(max_workers=2) as ex:
  for row in ex.map(job,['anchor_v3','anchor_v3_twinE']):
   with (OUT/'results.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
   print(row.get('method'),row.get('verified'),row.get('J'),row.get('error',''),flush=True)
