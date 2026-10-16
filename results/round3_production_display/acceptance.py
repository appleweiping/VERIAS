"""Final three-case production raw/display acceptance, fixed before two new API attempts."""
import concurrent.futures,hashlib,json,os,sys,time
from pathlib import Path
B=Path('/media/lenovo/data2/netlist2schematic/r3/codex_20261015');O=B/'production_display';T=O/'runtime'
os.environ['N2S_CACHE']=str(O/'llm_cache');os.environ['N2S_LEDGER']=str(O/'llm_ledger.jsonl')
sys.path[:0]=[str(T/'src'),str(T)]
from scripts.run_align_deepseek import load_item
from n2s.search import arrangement_context,run_arrangement
from n2s.agent import semantic_plan
from n2s.drawio import read_drawio
from n2s.config import profile
from n2s.pipeline import evaluate
from n2s.junctions import junction_report
from n2s.metrics import readability
from n2s import llm,agent
from probe.m3.agent import render_plan_v3,validate_plan
CASES=('five_transistor_ota','telescopic_ota','high_speed_comparator')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def inspect(path,c):
 s=read_drawio(path.read_text(),name=c.name,scene=True);cert=evaluate(c,s,via_drawio=False,cfg=profile('r3'))
 segs=[]
 for w in s.wires:
  if (w.net or '').casefold()!='tail':continue
  for p,q in zip(w.pts,w.pts[1:]):
   if p!=q:segs.append([list(p),list(q)])
 ys=sorted({p[1] for p,q in segs if abs(p[1]-q[1])<1e-6 and abs(p[0]-q[0])>1e-6})
 names=sorted({i.label.casefold() for i in s.insts.values() if i.role=='netlabel' and i.label})
 return {'file':path.name,'sha256':sha(path),'certificate':cert,'readability':readability(s),'junctions':junction_report(s),'tail_segments':segs,'tail_horizontal_levels':ys,'node_names':names}

def run(job):
 name,method,release=job
 def no_api(*a,**kw):raise RuntimeError('No API permitted during production search')
 llm._call=no_api
 item=load_item(O/'inputs'/f'{name}.sp');plan=None if release else json.loads((O/'plans'/f'al_{name}.json').read_text());folder=O/'release12' if release else O;stem=folder/'artifacts'/f'al_{name}__{method}__s0'
 t0=time.monotonic()
 try:
  row=run_arrangement(item,method=method,seed_block=0,plan_record=plan,artifact_stem=stem)
  raw=inspect(stem.with_suffix('.drawio'),item['circuit']);display=inspect(stem.with_suffix('.display.drawio'),item['circuit'])
  report=json.loads(stem.with_suffix('.display.json').read_text());trace=json.loads(stem.with_suffix('.candidates.json').read_text())
  checks={'raw_verified':raw['certificate']['verified'],'display_verified':display['certificate']['verified'],
         'visible_not_regressed':not raw['certificate']['visible_full'] or display['certificate']['visible_full'],
         'presentation_row_ok':row.get('presentation',{}).get('ok') is True,
         'presentation_hash_matches_saved':row.get('presentation',{}).get('output_sha256')==display['sha256'],
         'raw_hash_matches_search':row.get('draw_hash')==raw['sha256'],
         'all_junctions_marked':display['junctions']['all_branches_marked']}
  if name=='five_transistor_ota':
   checks.update(tail_one_horizontal_level=len(display['tail_horizontal_levels'])==1,
                 key_internal_names_present={'tail','vop'}.issubset(display['node_names']))
  result={'id':'al_'+name,'method':method,'seed_block':0,'api_calls_during_search':0,
          'row':row,'raw':raw,'display':display,'checks':checks,'passed':all(checks.values()),'wall_total':time.monotonic()-t0,
          'plan_status':(plan or {}).get('status','not_applicable'),'raw_pair_verdicts':((plan or {}).get('plan') or {}).get('pair_verdicts'),
          'model_conditioned_control':not release,'policy':'release12 independent no-LLM, plan_record=None' if release else 'new-context paired acceptance',
          'field_consumption':{'llm_source_candidates':sum(x['source'].startswith('llm') for x in trace),
                              'candidates_with_pair_edits':sum(bool(x['pair_edits']) for x in trace),
                              'requested_pair_edits':row.get('requested_pair_edits'),'selected_source':row.get('arr_source'),
                              'proposal_slots':row.get('proposal_slots'),'duplicate_refills':row.get('n_refill_dup')},
          'presentation_report':report}
 except Exception as e:result={'id':'al_'+name,'method':method,'passed':False,'error':str(e),'wall_total':time.monotonic()-t0}
 stem.with_suffix('.acceptance.json').write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
 (O/'artifacts').mkdir(parents=True,exist_ok=True);(O/'plans').mkdir(exist_ok=True)
 source={str(p.relative_to(T)):sha(p) for p in sorted(T.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
 (O/'source_hashes.json').write_text(json.dumps(source,indent=2))
 requests=[];contexts={};old=json.loads((O/'reused_5t_plan.json').read_text())
 for name in CASES:
  item=load_item(O/'inputs'/f'{name}.sp');ctx=arrangement_context(item,seed_block=0);contexts[name]=ctx
  params={'temperature':0.0,'max_tokens':4000 if name=='five_transistor_ota' else 8192,'thinking':{'type':'enabled'},'reasoning_effort':'high'}
  messages=render_plan_v3(ctx)
  requests.append({'id':'al_'+name,'source_sha256':item['sha256'],'model':'deepseek-flash','params':params,'messages':messages,
                   'request_sha256':llm._key('deepseek-flash',messages,params,0),'reuse_existing_plan':name=='five_transistor_ota'})
 (O/'requests.json').write_text(json.dumps(requests,indent=2))
 (O/'provenance.json').write_text(json.dumps({'scope':'Final production raw/display closure; fixed three development circuits, two arms each. Independent from the original pilot.',
  'reused_5t_plan_sha256':sha(O/'reused_5t_plan.json'),'runtime_archive_sha256':sha(O/'runtime.tar.gz'),
  'source_map_sha256':sha(O/'source_hashes.json'),'requests_sha256':sha(O/'requests.json'),'methods':['anchor_v3','anchor_v3_twinE'],'seed_block':0,
  'new_api_cases':['telescopic_ota','high_speed_comparator'],'max_http_attempts_per_new_case':1,'driver_sha256':sha(Path(__file__)),'budgets':{'arrangements':8,'moves':12,'labels':8,'seeds_per_arrangement':2}},indent=2))
 print('Frozen source, all three inputs and all requests before new calls',flush=True)
 actual=[];basechat=agent.chat
 def single_attempt_chat(*args,**kw):kw['retries']=1;return basechat(*args,**kw)
 agent.chat=single_attempt_chat
 for req in requests:
  name=req['id'].removeprefix('al_');ctx=contexts[name]
  if req['reuse_existing_plan']:
   validated=validate_plan(old.get('plan') or {},ctx)
   rec=dict(old);rec.update(status=validated.status,repairs=validated.repairs,n_arrangements=len(validated.arrangements),
     api_attempts_this_acceptance=0,live_calls_this_acceptance=0,reused_plan_prompt_sha256=old.get('prompt_sha256'),
     current_context_prompt_sha256=req['request_sha256'],prompt_matches_reused=old.get('prompt_sha256')==req['request_sha256'])
  else:
   attempts=[0];opener=llm.urllib.request.urlopen
   def counted(*args,**kw):attempts[0]+=1;return opener(*args,**kw)
   llm.urllib.request.urlopen=counted
   try:rec=semantic_plan(ctx,model=req['model'],request_params=req['params'],tag='final-production:'+name)
   finally:llm.urllib.request.urlopen=opener
   rec.update(api_attempts_this_acceptance=attempts[0],live_calls_this_acceptance=rec.get('live_calls',0))
   assert attempts[0]<=1
  rec['input_sha256']=req['source_sha256'];(O/'plans'/f"{req['id']}.json").write_text(json.dumps(rec,indent=2))
  actual.append({'id':req['id'],'status':rec.get('status'),'attempts':rec['api_attempts_this_acceptance'],'successful_live_responses':rec['live_calls_this_acceptance'],'usage':rec.get('usage'),'response_model':rec.get('response_model'),'finish_reason':(rec.get('response_metadata') or {}).get('finish_reason')})
  print('plan',actual[-1],flush=True)
 (O/'api_accounting.json').write_text(json.dumps(actual,indent=2))
 fixed=json.loads((O/'fixed12_manifest.json').read_text())
 release_names=[e['file'].removesuffix('.sp') for e in fixed['items']]
 (O/'release12/artifacts').mkdir(parents=True,exist_ok=True)
 (O/'release12/provenance.json').write_text(json.dumps({'purpose':'Final release fixed12 end-to-end acceptance, independent from paired model evaluation','source_manifest_sha256':fixed['manifest_sha256'],'runtime_archive_sha256':sha(O/'runtime.tar.gz'),'source_map_sha256':sha(O/'source_hashes.json'),'driver_sha256':sha(Path(__file__)),'input_sha256':{n:sha(O/'inputs'/f'{n}.sp') for n in release_names},'method':'anchor_v3_twinE','plan_record':None,'model_conditioned_edits':False,'seed_block':0,'workers':3,'api_calls':0,'budgets':{'arrangements':8,'moves':12,'labels':8,'seeds_per_arrangement':2}},indent=2))
 results=[];release_results=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as ex, concurrent.futures.ProcessPoolExecutor(max_workers=3) as rx:
  jobs={ex.submit(run,(name,method,False)):False for name in CASES for method in ['anchor_v3','anchor_v3_twinE']}
  jobs.update({rx.submit(run,(name,'anchor_v3_twinE',True)):True for name in release_names})
  for future in concurrent.futures.as_completed(jobs):
   r=future.result();is_release=jobs[future];dest=release_results if is_release else results;dest.append(r)
   (O/('release12/results.json' if is_release else 'results.json')).write_text(json.dumps(dest,indent=2))
   print('release12' if is_release else 'paired',r['id'],r['method'],r.get('passed'),r.get('checks'),r.get('error',''),flush=True)
 if not all(r['passed'] for r in results+release_results):raise SystemExit(1)
