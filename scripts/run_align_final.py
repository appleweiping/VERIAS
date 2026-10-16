"""Round3b frozen actual-unique-budget comparison. No API calls occur during search.

Commands: prepare, plans, run, job, report. Prepare freezes exact inputs/runtime;
plans makes or explicitly reuses identical current-context requests; run executes
isolated subprocesses with bounded lifetime and retains every planned failure.
"""
from __future__ import annotations
import argparse,concurrent.futures,csv,hashlib,importlib.metadata,json,os,platform,shutil,signal,statistics,subprocess,sys,tarfile,time
from urllib.parse import urlsplit,urlunsplit
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from scripts.run_align_deepseek import SAMPLE,DEV4,LATENCY3,load_item
PIN='8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18'
PARAMS={'temperature':0.,'max_tokens':16384,'thinking':{'type':'enabled'},'reasoning_effort':'high'}
ENV={'PYTHONHASHSEED':'0','N2S_PROFILE':'r3','N2S_CPSAT_DET':'1','N2S_CPSAT_WORKERS':'2'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,default=repr),encoding='utf-8')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def runtime_sources():
 paths=[]
 for folder in ('src','probe'):
  paths += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 paths += [ROOT/'scripts/run_align_deepseek.py',ROOT/'scripts/run_align_final.py',ROOT/'requirements.txt']
 return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
def checked_manifest(out):
 m=read(out/'manifest.json')
 for path,digest in m['runtime_sources'].items():
  if sha(ROOT/path)!=digest:raise ValueError('Runtime changed after freeze: '+path)
 for e in m['items']:
  if sha(out/'inputs'/e['file'])!=e['sha256']:raise ValueError('Input changed after freeze: '+e['file'])
 return m

def client(out):
 os.environ.update(N2S_CACHE=str(out/'cache'),N2S_LEDGER=str(out/'llm_ledger.jsonl'),N2S_ATTEMPT_LEDGER=str(out/'api_attempts.jsonl'))
 from n2s import llm
 llm.CACHE_DIR=out/'cache';llm.LEDGER=out/'llm_ledger.jsonl';llm.ATTEMPT_LEDGER=out/'api_attempts.jsonl'
 return llm

def prepare(args):
 out=args.out;out.mkdir(parents=True,exist_ok=True)
 if (out/'manifest.json').exists():raise ValueError('Refusing to overwrite a frozen manifest')
 from n2s.search import arrangement_context
 from probe.m3.agent import render_plan_v3
 llm=client(out);names=list(DEV4) if args.phase=='dev' else list(SAMPLE)
 reference=read(args.reference_manifest)
 if reference.get('source_commit')!=PIN:raise ValueError('Reference manifest has a different upstream pin')
 refs={e['file']:e['sha256'] for e in reference['items']}
 shutil.copyfile(args.reference_manifest,out/'source_manifest.json')
 items=[];requests=[]
 for name in names:
  src=args.data/(name+'.sp');dest=out/'inputs'/src.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(src,dest)
  if refs.get(src.name)!=sha(dest):raise ValueError('Input does not match the previously audited upstream manifest: '+src.name)
  item=load_item(dest);ctx=arrangement_context(item);msgs=render_plan_v3(ctx)
  items.append({'id':item['id'],'file':src.name,'sha256':sha(dest),'n_dev':len(item['circuit'].devices),'split':'dev' if name in DEV4 else 'acceptance','upstream_path':f'examples/{name}/{name}.sp'})
  requests.append({'id':item['id'],'model':args.model,'params':PARAMS,'messages':msgs,'request_sha256':llm._key(args.model,msgs,PARAMS,0),'input_sha256':sha(dest)})
 sources=runtime_sources()
 with tarfile.open(out/'frozen_runtime.tar.gz','w:gz') as tar:
  for path in sources:tar.add(ROOT/path,arcname=path)
 endpoint=urlsplit(llm._endpoint(args.model)[0]);endpoint=urlunsplit((endpoint.scheme,endpoint.hostname+(':'+str(endpoint.port) if endpoint.port else ''),endpoint.path,'',''))
 m={'phase':args.phase,'source_commit':PIN,'source_manifest_sha256':sha(out/'source_manifest.json'),'endpoint':endpoint,'source_url':'https://github.com/ALIGN-analoglayout/ALIGN-public/tree/master/examples','items':items,'runtime_sources':sources,'runtime_archive_sha256':sha(out/'frozen_runtime.tar.gz'),'model':args.model,'request_params':PARAMS,'api_timeout':180,'max_api_attempts':2,'seeds':[0,100],'methods':['anchor_v3_twinE','anchor_v3'],'rule_default_seeds':[0],'budget':{'target':24,'max_attempts':256,'max_seconds':900,'proxy_candidates':16},'job_hard_timeout':1020,'workers':3,'environment':ENV,'latency_cases':list(LATENCY3),'latency_extra_target_cap':24,'latency_formula':'floor(model total request latency / median(actual route seconds per unique of two strong control seeds)), capped at 24','quality_policy':'r3b-bounded-visibility-v1','unique_definition':'new placement/effective-label-set and new routed drawing; failed verification outcomes count; duplicate routes/proxy lookahead charged separately','failure_policy':'preserve all planned rows; equal-budget comparison requires both arms reach target; never count refills/duplicates as unique','shared_space':'whole-stage grouping, main/top/bottom order, per-block mirrors, legal satellites, independent legal soft-pair add/drop subsets, paired-safe device/block moves, identical eligible-net labels; common bounded sampler is not exhaustive','control_policy':'fixed topology/rule decisions; no plan is loaded for control or default jobs'}
 dump(out/'manifest.json',m);dump(out/'requests.json',requests)
 versions={}
 for package in ('ortools','networkx','numpy','scipy','defusedxml'):
  try:versions[package]=importlib.metadata.version(package)
  except importlib.metadata.PackageNotFoundError:versions[package]=None
 dump(out/'runtime_environment.json',{'python':sys.version,'platform':platform.platform(),'packages':versions,'required_environment':ENV})
 dump(out/'preregistration.json',{'manifest_sha256':sha(out/'manifest.json'),'request_sha256':sha(out/'requests.json'),'frozen_before_api':True,'formal_comparison_requires_common_root_release_freeze':True})
 print(json.dumps({'phase':args.phase,'cases':len(items),'manifest_sha256':sha(out/'manifest.json')}))

def plans(args):
 out=args.out;m=checked_manifest(out);client(out)
 from n2s.agent import semantic_plan
 from n2s.search import arrangement_context
 from probe.m3.agent import validate_plan
 requests={r['id']:r for r in read(out/'requests.json')}
 account=read(out/'api_accounting.json') if (out/'api_accounting.json').exists() else []
 for e in m['items']:
  p=out/'plans'/f"{e['id']}.json"
  if p.exists():
   existing=read(p)
   if existing.get('prompt_sha256')!=requests[e['id']]['request_sha256']:
    raise ValueError('Existing plan request differs from frozen request')
   continue
  req=requests[e['id']];ctx=arrangement_context(load_item(out/'inputs'/e['file']))
  reused=args.reuse_plans/f"{e['id']}.json" if args.reuse_plans else None
  if reused is not None and reused.exists() and read(reused).get('prompt_sha256')==req['request_sha256']:
   rec=read(reused);v=validate_plan(rec.get('plan'),ctx)
   rec.update(status=v.status,repairs=v.repairs,reused_from=str(reused),fresh_http_attempts_this_phase=0,fresh_successes_this_phase=0)
  else:
   if args.no_new_calls:raise ValueError('No exact frozen response available for '+e['id'])
   rec=semantic_plan(ctx,model=m['model'],request_params=m['request_params'],tag='round3b:'+e['id'],use_cache=False,timeout=m['api_timeout'],retries=m['max_api_attempts'])
   rec.update(fresh_http_attempts_this_phase=len(rec.get('attempts') or []),fresh_successes_this_phase=sum(a.get('success') is True for a in rec.get('attempts') or []))
  rec['input_sha256']=e['sha256'];dump(p,rec)
  account.append({'id':e['id'],'status':rec['status'],'response_model':rec.get('response_model'),'response_id':rec.get('response_id'),'usage':rec['usage'],'fresh_attempts':rec['fresh_http_attempts_this_phase'],'fresh_successes':rec['fresh_successes_this_phase'],'finish_reason':(rec.get('response_metadata') or {}).get('finish_reason')})
  dump(out/'api_accounting.json',account);print(json.dumps(account[-1]),flush=True)

def jobs(m):
 for e in m['items']:
  for seed in m['seeds']:
   for method in m['methods']:yield e['id'],method,seed,'primary',m['budget']['target']
  yield e['id'],'rule_default',0,'default',1

def stem_for(out,cid,method,seed,group):return out/group/'artifacts'/f'{cid}__{method}__s{seed}'

def partial_accounting(stem):
 """Retain completed work and the unfinished attempt when a worker is killed.

 A routed evaluation's exact CPU cost cannot be recovered from an incomplete
 process; report wall time separately instead of inventing missing timings.
 """
 path=stem.with_suffix('.attempts.jsonl');events=[]
 if path.exists():
  for line in path.read_text(encoding='utf-8').splitlines():
   try:events.append(json.loads(line))
   except json.JSONDecodeError:pass  # an interrupted final write is not a completed attempt
 starts=[e for e in events if e.get('event')=='start']
 done=[e for e in events if e.get('event')=='finish']
 unique=[e for e in done if e.get('status')=='unique_evaluated']
 ended={e['attempt'] for e in done}
 return {'n_attempts':len(starts),'n_finished_attempts':len(done),'n_unique':len(unique),
         'n_unique_drawings':len({e['draw_hash'] for e in unique}),
         'n_routed_requests_completed':sum('draw_hash' in e for e in done),
         'completed_attempt_seconds':sum(e.get('elapsed',0) for e in done),
         'unfinished_attempts':[e for e in starts if e['attempt'] not in ended],
         'accounting_incomplete':True}

def job(args):
 out=args.out;m=checked_manifest(out)
 if any(os.environ.get(k)!=v for k,v in ENV.items()):raise ValueError('Set frozen environment before Python startup')
 from n2s.search import run_arrangement
 from probe.m3.unique_search import UniqueBudget
 from n2s.selection_quality import filter_candidates
 llm=client(out)
 def no_api(*a,**kw):raise RuntimeError('No API allowed in layout worker')
 llm._call=no_api
 e=next(e for e in m['items'] if e['id']==args.cid);item=load_item(out/'inputs'/e['file'])
 plan=read(out/'plans'/f"{e['id']}.json") if args.method=='anchor_v3' else None
 if plan is not None and plan['input_sha256']!=e['sha256']:raise ValueError('Plan input mismatch')
 budget=UniqueBudget(**dict(m['budget'],target=args.target))
 stem=stem_for(out,args.cid,args.method,args.seed,args.group)
 if stem.with_suffix('.row.json').exists():raise ValueError('Refusing to overwrite completed job')
 row=run_arrangement(item,method=args.method,seed_block=args.seed,plan_record=plan,artifact_stem=stem,unique_budget=budget,selection_filter=filter_candidates)
 from n2s.drawio import read_drawio
 from n2s.pipeline import evaluate
 from n2s.config import profile
 rawpath=stem.with_suffix('.drawio')
 rawcert=evaluate(item['circuit'],read_drawio(rawpath.read_text(encoding='utf-8'),name=item['circuit'].name,scene=True),via_drawio=False,cfg=profile('r3'))
 dump(stem.with_suffix('.raw.cert.json'),{'sha256':sha(rawpath),'certificate':rawcert})
 row.update(in_memory_verified=row['verified'],verified=rawcert['verified'],raw_file_sha256=sha(rawpath))
 for key in ('visible_full','visual_severe','visual_warnings','visual_details'):row[key]=rawcert.get(key)
 display=stem.with_suffix('.display.drawio')
 if display.exists():
  dc=evaluate(item['circuit'],read_drawio(display.read_text(encoding='utf-8'),name=item['circuit'].name,scene=True),via_drawio=False,cfg=profile('r3'))
  dump(stem.with_suffix('.display.cert.json'),{'sha256':sha(display),'certificate':dc})
  row.update(display_file_sha256=sha(display),display_verified=dc['verified'],display_visible_full=dc['visible_full'],display_visual_severe=dc['visual_severe'],display_visual_warnings=dc['visual_warnings'])
 row.update(group=args.group,expected_unique=args.target,api_calls_during_search=0,
            source_manifest_sha256=sha(out/'manifest.json'),source_request_sha256=(plan or {}).get('prompt_sha256'))
 dump(stem.with_suffix('.row.json'),row)
 print(json.dumps({'id':args.cid,'method':args.method,'seed':args.seed,'n_unique':row['n_unique'],'target':args.target,'budget_status':row['budget_status'],'verified':row['verified'],'J':row['J']}),flush=True)

def run_one(args,m,j):
 cid,method,seed,group,target=j;stem=stem_for(args.out,cid,method,seed,group);rowpath=stem.with_suffix('.row.json')
 if rowpath.exists():return read(rowpath)
 stem.parent.mkdir(parents=True,exist_ok=True)
 command=[sys.executable,str(Path(__file__).resolve()),'job','--out',str(args.out),'--cid',cid,'--method',method,'--seed',str(seed),'--group',group,'--target',str(target)]
 t=time.monotonic();env=dict(os.environ,**ENV)
 with stem.with_suffix('.log').open('w') as log:
  proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
  try:code=proc.wait(timeout=m['job_hard_timeout'])
  except subprocess.TimeoutExpired:
   if os.name=='posix':os.killpg(proc.pid,signal.SIGKILL)
   else:proc.kill()
   proc.wait();code='hard_timeout'
 if rowpath.exists():return read(rowpath)
 row={'id':cid,'method':method,'seed_block':seed,'group':group,'expected_unique':target,'verified':False,'budget_complete':False,'budget_status':'job_failed','exit_code':code,'wall':time.monotonic()-t,'api_calls_during_search':0,
      **partial_accounting(stem)}
 dump(rowpath,row);return row

def run(args):
 m=checked_manifest(args.out);todo=list(jobs(m))
 if args.ids:
  wanted={'al_'+s.removeprefix('al_') for s in args.ids.split(',')};todo=[j for j in todo if j[0] in wanted]
 if args.groups:todo=[j for j in todo if j[3] in args.groups.split(',')]
 if args.seeds:todo=[j for j in todo if j[2] in {int(s) for s in args.seeds.split(',')}]
 with concurrent.futures.ThreadPoolExecutor(max_workers=min(3,args.workers)) as ex:
  fs=[ex.submit(run_one,args,m,j) for j in todo]
  for f in concurrent.futures.as_completed(fs):
   r=f.result();print(json.dumps({k:r.get(k) for k in ('id','method','seed_block','group','budget_status','n_unique','verified','J')}),flush=True)
 report(args)

def report(args):
 out=args.out;m=checked_manifest(out);rows=[]
 for cid,method,seed,group,target in jobs(m):
  p=stem_for(out,cid,method,seed,group).with_suffix('.row.json')
  rows.append(read(p) if p.exists() else {'id':cid,'method':method,'seed_block':seed,'group':group,'expected_unique':target,'budget_status':'not_run','verified':False})
 fields=['id','method','seed_block','group','expected_unique','n_unique','n_unique_drawings','budget_complete','budget_status','n_attempts','n_routed_requests','n_computed_engine','verified','visible_full','display_verified','display_visible_full','J','X','Lw','B','WL','area','visual_severe','visual_warnings','display_visual_severe','display_visual_warnings','wall','actual_eval_seconds','arr_source','stage','n_soft_edits','llm_status','raw_proposals','geometry_duplicate_attempts','n_eval_arr','n_eval_move','n_eval_label']
 with (out/'comparison.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
 pairs=[]
 for e in m['items']:
  for seed in m['seeds']:
   arms={r['method']:r for r in rows if r['id']==e['id'] and r['seed_block']==seed and r['group']=='primary'}
   a,b=arms['anchor_v3'],arms['anchor_v3_twinE'];eligible=all(r.get('verified') and r.get('budget_complete') for r in (a,b))
   pairs.append({'id':e['id'],'seed_block':seed,'equal_complete_verified':bool(eligible),'llm_unique':a.get('n_unique'),'control_unique':b.get('n_unique'),'delta_J':a['J']-b['J'] if eligible else None,
                 'llm_status':a.get('llm_status'),'llm_budget_status':a.get('budget_status'),'control_budget_status':b.get('budget_status'),
                 'llm_visual_severe':a.get('visual_severe'),'control_visual_severe':b.get('visual_severe'),
                 'llm_display_visible_full':a.get('display_visible_full'),'control_display_visible_full':b.get('display_visible_full')})
 api=[]
 for p in sorted((out/'plans').glob('*.json')) if (out/'plans').exists() else []:
  r=read(p);api.append({'id':p.stem,'response_model':r.get('response_model'),'response_id':r.get('response_id'),'status':r['status'],'usage':r.get('usage'),'fresh_successes':r.get('fresh_successes_this_phase',0),'fresh_attempts':r.get('fresh_http_attempts_this_phase',0),'latency_total':r.get('latency_total'),'configured_cost_usd':None})
 summary={'planned_primary':len(m['items'])*4,'planned_default':len(m['items']),
          'completed_rows':sum(r['budget_status']!='not_run' for r in rows),'verified_rows':sum(r.get('verified',False) for r in rows),
          'equal_complete_verified_pairs':sum(p['equal_complete_verified'] for p in pairs),'pairs':pairs,'api':api,
          'all_rows':rows,'limitations':['Two layout seeds share one frozen model response per case; this measures search-seed variation, not model sampling variation.','Only paired runs that both reach N and verify qualify as equal-budget pairs; all other planned rows remain in coverage denominators.']}
 dump(out/'summary.json',summary)
 print(json.dumps({k:v for k,v in summary.items() if k not in ('all_rows','pairs','api','limitations')}))

def latency(args):
 out=args.out;m=checked_manifest(out);todo=[];protocol=[]
 for name in m['latency_cases']:
  cid='al_'+name
  if not any(e['id']==cid for e in m['items']):continue
  baseline=[read(stem_for(out,cid,'anchor_v3_twinE',s,'primary').with_suffix('.row.json')) for s in m['seeds']]
  if not all(r.get('budget_complete') for r in baseline):
   protocol.append({'id':cid,'status':'baseline_budget_exhausted','extra_unique':0});continue
  per=statistics.median(r['actual_eval_seconds']/r['n_unique'] for r in baseline)
  plan=read(out/'plans'/f'{cid}.json');delay=plan.get('latency_total') or plan.get('latency',0)
  bonus=min(m['latency_extra_target_cap'],int(delay/max(per,1e-9)))
  target=m['budget']['target']+bonus
  protocol.append({'id':cid,'status':'scheduled','model_seconds':delay,'baseline_median_seconds_per_unique':per,
                   'extra_unique':bonus,'target':target,'interpretation':'route-time allowance, not identical end-to-end wall clock'})
  todo.extend((cid,'anchor_v3_twinE',seed,'latency',target) for seed in m['seeds'])
 dump(out/'latency_protocol.json',protocol)
 with concurrent.futures.ThreadPoolExecutor(max_workers=min(3,args.workers)) as ex:
  results=list(ex.map(lambda j:run_one(args,m,j),todo))
 dump(out/'latency_results.json',results)

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','plans','run','job','report','latency']);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--data',type=Path);p.add_argument('--reference-manifest',type=Path,default=ROOT/'results/round3_align_deepseek/manifest.json');p.add_argument('--phase',choices=['dev','formal'],default='formal');p.add_argument('--model',default='deepseek-flash');p.add_argument('--reuse-plans',type=Path);p.add_argument('--no-new-calls',action='store_true')
 p.add_argument('--workers',type=int,default=3);p.add_argument('--ids');p.add_argument('--groups');p.add_argument('--seeds');p.add_argument('--cid');p.add_argument('--method');p.add_argument('--seed',type=int,default=0);p.add_argument('--group',default='primary');p.add_argument('--target',type=int,default=24)
 a=p.parse_args();a.out=a.out.resolve();globals()[a.command](a)
if __name__=='__main__':main()
