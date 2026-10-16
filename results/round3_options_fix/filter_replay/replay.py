"""SC-filter option-contract replay; no API or primary-result replacement."""
import concurrent.futures,hashlib,importlib.util,json,sys,time
from pathlib import Path
B=Path('/media/lenovo/data2/netlist2schematic/r3/codex_20261015');O=B/'options_contract_replay';T=O/'runtime';S=B/'align_deepseek_v2'
sys.path[:0]=[str(T/'src'),str(T)]
from scripts.run_align_deepseek import checked_item
from n2s.search import run_arrangement
from n2s.drawio import read_drawio
from n2s.pipeline import evaluate
from n2s.config import profile
cid='al_switched_capacitor_filter'
m=json.loads((S/'manifest.json').read_text());entry=next(x for x in m['items'] if x['id']==cid)
plan=json.loads((S/'plans'/f'{cid}.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(method):
 item=checked_item(entry,S/'inputs');t0=time.monotonic();stem=O/'artifacts'/f'{cid}__{method}__s0'
 try:
  row=run_arrangement(item,method=method,seed_block=0,plan_record=plan,artifact_stem=stem)
  row.update(id=cid,method=method,seed_block=0,wall_total=time.monotonic()-t0,classification='Post-freeze option contract repair; excluded from original primary table',api_calls_this_replay=0,plan_sha256=sha(S/'plans'/f'{cid}.json'))
 except Exception as e:row={'id':cid,'method':method,'seed_block':0,'error':str(e)}
 stem.with_suffix('.json').write_text(json.dumps(row,indent=2));return row
if __name__=='__main__':
 (O/'artifacts').mkdir(parents=True,exist_ok=True)
 changes={f:{'frozen':sha(B/'tree'/f),'replay':sha(T/f)} for f in ['src/n2s/extract.py','src/n2s/semantics.py']}
 (O/'provenance.json').write_text(json.dumps({'frozen_archive_sha256':sha(S/'frozen_runtime.tar.gz'),'changes':changes,'only_overlay':list(changes),'manifest_sha256':m['manifest_sha256'],'plan_sha256':sha(S/'plans'/f'{cid}.json'),'raw_sha256':sha(S/'inputs/switched_capacitor_filter.sp'),'workers':5,'actual_api_calls':0,'seed_block':0},indent=2))
 item=checked_item(entry,S/'inputs');pre=[]
 for method in m['methods']:
  p=S/'artifacts'/f'{cid}__{method}__s0.drawio';sch=read_drawio(p.read_text(),name=item['circuit'].name,scene=True)
  v=evaluate(item['circuit'],sch,via_drawio=False,cfg=profile('r3'));pre.append({'method':method,'artifact_sha256':sha(p),'verdict':v})
 (O/'saved_file_preflight.json').write_text(json.dumps(pre,indent=2))
 assert all(r['verdict']['verified'] for r in pre), [(r['method'],r['verdict'].get('issues')) for r in pre]
 print('Saved original SC files now pass contract: 5/5; search starting',flush=True)
 with concurrent.futures.ProcessPoolExecutor(max_workers=5) as ex:
  jobs=[ex.submit(run,method) for method in m['methods']]
  for f in concurrent.futures.as_completed(jobs):
   row=f.result()
   with (O/'results.jsonl').open('a') as out:out.write(json.dumps(row)+'\n')
   print(row.get('method'),row.get('verified'),row.get('J'),row.get('wall_total'),row.get('error',''),flush=True)
