"""Read-only post-run accounting; does not select or rerun any candidate."""
import argparse,collections,csv,hashlib,json,statistics
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();O=a.out
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=read(O/'manifest.json');rows=[];details=[]

def metric(cert,prefix):
 d={prefix+k:cert.get(v) for k,v in [('verified','verified'),('visible_full','visible_full'),('visual_severe','visual_severe'),('visual_warnings','visual_warnings'),('X','crossings'),('Lw','label_wire_syms'),('B','bends'),('WL','wirelength')]}
 d[prefix+'J']=cert['crossings']+cert['label_wire_syms']
 d[prefix+'area']=round(cert['area_per_dev']*max(1,cert['n_dev']))
 return d

for item in m['items']:
 for group,seeds,methods in [('primary',m['seeds'],m['methods']),('default',[0],['rule_default'])]:
  for seed in seeds:
   for method in methods:
    stem=O/group/'artifacts'/f"{item['id']}__{method}__s{seed}";rp=stem.with_suffix('.row.json')
    raw=read(rp) if rp.exists() else {'budget_status':'not_run','verified':False}
    r={'id':item['id'],'split':item['split'],'method':method,'seed_block':seed,'group':group}
    for k in ('budget_status','budget_complete','expected_unique','n_unique','n_unique_drawings','n_attempts','n_routed_requests','n_computed_engine','n_finished_attempts','accounting_incomplete','verified','J','X','Lw','B','WL','area','wall','actual_eval_seconds','llm_status','raw_proposals','n_eval_arr','n_eval_move','n_eval_label','geometry_duplicate_attempts','tie_fired','dir_mirrored','arr_source','stage'):
     r[k]=raw.get(k)
    r['completed']=rp.exists()
    for kind in ('raw','display'):
     path=stem.with_suffix('.drawio' if kind=='raw' else '.display.drawio');cp=stem.with_suffix('.'+kind+'.cert.json')
     if cp.exists():
      cv=read(cp);assert path.exists() and sha(path)==cv['sha256']
      rowhash=raw.get(kind+'_file_sha256');assert rowhash is None or rowhash==cv['sha256']
      r.update(metric(cv['certificate'],kind+'_'));r[kind+'_sha256']=cv['sha256'];r[kind+'_file']=str(path.relative_to(O))
    candpath=stem.with_suffix('.candidates.json')
    if candpath.exists():
     cs=read(candpath);ats=[json.loads(x) for x in stem.with_suffix('.attempts.jsonl').read_text().splitlines()]
     fs=[x for x in ats if x['event']=='finish'];uq=[x for x in fs if x['status']=='unique_evaluated']
     assert len(cs)==len(uq)==raw['n_unique']==raw['n_unique_drawings']
     assert len({x['draw_hash'] for x in uq})==len(uq)
     assert len({(x['placement_hash'],tuple(x['effective_labels'])) for x in uq})==len(uq)
     lineage={}
     for c in cs:lineage[c['index']]=c['source'].startswith('llm') or (c['parent'] is not None and lineage[c['parent']])
     sel=next(c for c in cs if c['selected']);lf=[x for x in fs if x['source'].startswith('llm')]
     r.update(llm_direct_unique=sum(c['source'].startswith('llm') for c in cs),llm_descended_unique=sum(lineage.values()),selected_llm_descended=lineage[sel['index']],selected_source=sel['source'])
     det={'id':item['id'],'method':method,'seed_block':seed,'group':group,'attempt_status_counts':dict(collections.Counter(x['status'] for x in fs)),'llm_attempt_status_counts':dict(collections.Counter(x['status'] for x in lf)),'selected_source':sel['source'],'selected_llm_descended':lineage[sel['index']],'planning_audit':raw.get('planning_audit'),'validation_repairs':raw.get('validation_repairs'),'selection_quality':raw.get('selection_quality'),'direction_normalization_report':raw.get('direction_normalization_report'),'unique_trace_consistent':True}
     if method=='anchor_v3':
      pr=read(O/'plans'/f"{item['id']}.json");finish=(pr.get('response_metadata') or {}).get('finish_reason')
      if pr['status']=='call_failed':category='api_failure'
      elif finish=='length':category='output_length_failure'
      elif pr['status']=='invalid':category='format_or_schema_invalid'
      elif not raw.get('raw_proposals'):category='all_proposals_rejected'
      elif not lf:category='budget_precluded_model_proposals'
      elif not r['llm_direct_unique']:
       category='all_proposals_duplicate' if all(x['status'].startswith('duplicate') for x in lf) else 'no_new_model_candidate_other'
      else:category='new_model_candidates'
      r['model_candidate_category']=category;det['model_candidate_category']=category
     details.append(det)
    rows.append(r)

fields=list(dict.fromkeys(k for r in rows for k in r))
with (O/'raw_display_comparison.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
pairs=[]
for item in m['items']:
 for seed in m['seeds']:
  rs={r['method']:r for r in rows if r['id']==item['id'] and r['seed_block']==seed and r['group']=='primary'}
  model,control=rs['anchor_v3'],rs['anchor_v3_twinE']
  eq=all(r.get('budget_complete') and r.get('n_unique')==m['budget']['target'] and r.get('n_unique_drawings')==m['budget']['target'] for r in (model,control))
  ok=eq and all(r.get('raw_verified') for r in (model,control))
  pp={'id':item['id'],'split':item['split'],'seed_block':seed,'equal_unique_target_complete':bool(eq),'equal_unique_verified':bool(ok),'model_budget_status':model['budget_status'],'control_budget_status':control['budget_status'],'model_unique':model.get('n_unique'),'control_unique':control.get('n_unique'),'model_status':model.get('llm_status'),'model_candidate_category':model.get('model_candidate_category'),'selected_llm_descended':model.get('selected_llm_descended')}
  for k in ('J','X','Lw','B','WL','area','wall','actual_eval_seconds',*[kind+'_'+v for kind in ('raw','display') for v in ('J','X','Lw','B','WL','area','visual_severe','visual_warnings')]):
   av,bv=model.get(k),control.get(k);pp['model_'+k]=av;pp['control_'+k]=bv;pp['delta_'+k]=av-bv if isinstance(av,(int,float)) and isinstance(bv,(int,float)) else None
  pairs.append(pp)
with (O/'paired_deltas.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,list(pairs[0]));w.writeheader();w.writerows(pairs)
summary={'manifest_sha256':sha(O/'manifest.json'),'planned_primary_rows':48,'planned_default_rows':12,'planned_pairs':24,'completed_primary_rows':sum(r['completed'] for r in rows if r['group']=='primary'),'completed_default_rows':sum(r['completed'] for r in rows if r['group']=='default'),'equal_unique_target_pairs':sum(x['equal_unique_target_complete'] for x in pairs),'equal_unique_verified_pairs':sum(x['equal_unique_verified'] for x in pairs),'arms':{},'pair_quality':{},'model_categories':dict(collections.Counter(r.get('model_candidate_category','unavailable') for r in rows if r['group']=='primary' and r['method']=='anchor_v3'))}
for method in [*m['methods'],'rule_default']:
 rs=[r for r in rows if r['method']==method]
 summary['arms'][method]={'planned':len(rs),'completed':sum(r['completed'] for r in rs),'budget_complete':sum(bool(r.get('budget_complete')) for r in rs),'statuses':dict(collections.Counter(r.get('budget_status') for r in rs))}
 for kind in ('raw','display'):
  ks=[r for r in rs if kind+'_verified' in r]
  summary['arms'][method][kind]={'present':len(ks),'verified':sum(bool(r[kind+'_verified']) for r in ks),'full_visible':sum(bool(r[kind+'_visible_full']) for r in ks),'zero_severe':sum(r[kind+'_visual_severe']==0 for r in ks),'severe_sum':sum(r[kind+'_visual_severe'] for r in ks),'warnings_sum':sum(r[kind+'_visual_warnings'] for r in ks)}
for name,ps in [('all_equal_verified',[x for x in pairs if x['equal_unique_verified']]),('dev_equal_verified',[x for x in pairs if x['equal_unique_verified'] and x['split']=='dev']),('acceptance_equal_verified',[x for x in pairs if x['equal_unique_verified'] and x['split']=='acceptance'])]:
 ds=[x['delta_J'] for x in ps]
 summary['pair_quality'][name]={'pairs':len(ps),'model_wins':sum(x<0 for x in ds),'ties':sum(x==0 for x in ds),'model_losses':sum(x>0 for x in ds),'mean_model_J':statistics.mean(x['model_J'] for x in ps) if ps else None,'mean_control_J':statistics.mean(x['control_J'] for x in ps) if ps else None,'mean_delta_J':statistics.mean(ds) if ps else None}
 summary['pair_quality'][name]['metric_means']={}
 for k in ('J','X','Lw','B','WL','area','wall','actual_eval_seconds',*[kind+'_'+v for kind in ('raw','display') for v in ('J','X','Lw','B','WL','area')]):
  summary['pair_quality'][name]['metric_means'][k]={side:statistics.mean(x[side+'_'+k] for x in ps) if ps else None for side in ('model','control','delta')}
 summary['pair_quality'][name]['maximum_deltas']={}
 for k in ('J','B','WL','area','wall','actual_eval_seconds',*[kind+'_'+v for kind in ('raw','display') for v in ('J','B','WL','area')]):
  if ps:
   worst=max(ps,key=lambda x:x['delta_'+k])
   summary['pair_quality'][name]['maximum_deltas'][k]={v:worst[v] for v in ('id','seed_block','model_'+k,'control_'+k,'delta_'+k)}
plan_summary=[]
for item in m['items']:
 pr=read(O/'plans'/f"{item['id']}.json")
 rs=[r for r in rows if r['id']==item['id'] and r['method']=='anchor_v3']
 plan_summary.append({'id':item['id'],'split':item['split'],'status':pr['status'],'finish_reason':(pr.get('response_metadata') or {}).get('finish_reason'),'response_model':pr.get('response_model'),'response_id':pr.get('response_id'),'request_sha256':pr['prompt_sha256'],'input_sha256':pr['input_sha256'],'raw_requested_proposals':int(isinstance(pr.get('plan',{}).get('primary'),dict))+len(pr.get('plan',{}).get('alternatives') or []),'n_arrangements':pr.get('n_arrangements'),'raw_pair_verdicts':len(pr.get('plan',{}).get('pair_verdicts') or []),'validation_repairs':pr.get('repairs'),'latency_total':pr.get('latency_total'),'usage':pr.get('usage'),'fresh_attempts_this_trial':pr.get('fresh_http_attempts_this_phase'),'fresh_successes_this_trial':pr.get('fresh_successes_this_phase'),'layout_repetitions':[{'seed':r['seed_block'],'category':r.get('model_candidate_category'),'direct_unique':r.get('llm_direct_unique'),'descended_unique':r.get('llm_descended_unique'),'selected_llm_descended':r.get('selected_llm_descended')} for r in rs]})
summary['plans']={'circuits':len(plan_summary),'statuses':dict(collections.Counter(x['status'] for x in plan_summary)),'finish_reasons':dict(collections.Counter(x['finish_reason'] for x in plan_summary)),'fresh_attempts_this_trial':sum(x['fresh_attempts_this_trial'] or 0 for x in plan_summary)}
summary['search_J_matches_saved_raw_J']=all(r['J']==r.get('raw_J') for r in rows if r.get('raw_verified'))
(O/'plan_summary.json').write_text(json.dumps(plan_summary,indent=2))
(O/'field_consumption.json').write_text(json.dumps(details,indent=2))
latency=[]
if (O/'latency_protocol.json').exists():
 for protocol in read(O/'latency_protocol.json'):
  for seed in m['seeds']:
   cid=protocol['id'];stem=O/'latency/artifacts'/f'{cid}__anchor_v3_twinE__s{seed}';rp=stem.with_suffix('.row.json')
   r=read(rp) if rp.exists() else {'budget_status':'not_run','verified':False}
   d=dict(protocol,seed_block=seed,extra_completed=rp.exists())
   for k in ('budget_status','budget_complete','expected_unique','n_unique','n_attempts','n_routed_requests','wall','actual_eval_seconds','J','X','Lw','B','WL','area'):d['extra_'+k]=r.get(k)
   for method,prefix in [('anchor_v3','model'),('anchor_v3_twinE','control')]:
    br=next(x for x in rows if x['id']==cid and x['seed_block']==seed and x['method']==method and x['group']=='primary')
    for k in ('J','X','Lw','B','WL','area','wall','actual_eval_seconds','n_unique','budget_status'):d[prefix+'_'+k]=br.get(k)
   for kind in ('raw','display'):
    cp=stem.with_suffix('.'+kind+'.cert.json');path=stem.with_suffix('.drawio' if kind=='raw' else '.display.drawio')
    if cp.exists():
     cv=read(cp);assert sha(path)==cv['sha256'];d.update(metric(cv['certificate'],'extra_'+kind+'_'))
   latency.append(d)
if latency:
 with (O/'latency_comparison.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in latency for k in r)));w.writeheader();w.writerows(latency)
 summary['latency']={'planned_rows':6,'records':len(latency),'completed_rows':sum(x['extra_completed'] for x in latency),'statuses':dict(collections.Counter(x['extra_budget_status'] for x in latency)),'verified':sum(bool(x.get('extra_raw_verified')) for x in latency),'display_full_visible':sum(bool(x.get('extra_display_visible_full')) for x in latency),'interpretation':'Separate route-time allowance; no claim of equal end-to-end wall time.'}
(O/'analysis_summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
