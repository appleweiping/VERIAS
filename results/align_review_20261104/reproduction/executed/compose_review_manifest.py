"""Compose display evidence without rewriting immutable strict campaign outcomes."""
from pathlib import Path
import argparse,copy,json,hashlib
root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--allow-incomplete',action='store_true');args=ap.parse_args()
prepared=json.loads(Path('/workspace/n2s-cloud/continuation/source-ground-context/prepared-55-v2/manifest.json').read_text())
raw=json.loads((root/'RUN_MANIFEST.json').read_text())
if not args.allow_incomplete and raw['completed']!=55:raise SystemExit('Final composition requires all55 actual strict records')
supp_path=Path('/workspace/n2s-cloud/continuation/source-ground-context/FINAL_SUPPLEMENTAL_RESULTS.json')
supp=json.loads(supp_path.read_text()) if supp_path.exists() else {'rows':[]}
supp_rows={r['id']:r for r in supp['rows']}
supp_base=Path('/workspace/n2s-cloud/continuation/source-ground-context/comparator-repair-01/cdb_lfa_comparator_clocked/record.json')
supp_generation=json.loads(supp_base.read_text()) if supp_base.exists() else None
visual_path=root/'ACTUAL_VISUAL_REVIEW.json';visual_data=json.loads(visual_path.read_text());visual={r['id']:r for r in visual_data['pairs']};derived_visual={r['id']:r for r in visual_data.get('derived_artifact_reviews',[])}
df_path=root/'ACTUAL_DF_LAYOUT_ONLY.json';df={r['id']:r for r in json.loads(df_path.read_text())['pairs']} if df_path.exists() else {}
context_path=root/'SOURCE_CONTEXT_REVALIDATION.json';contexts=json.loads(context_path.read_text()).get('pairs',{}) if context_path.exists() else {}
validation_path=root/'CURRENT_ARTIFACT_VALIDATION.json';validations=json.loads(validation_path.read_text()).get('pairs',{}) if validation_path.exists() else {}
records=[]
for meta in prepared['pairs']:
 path=root/meta['id']/'record.json'
 if path.exists():record=json.loads(path.read_text())
 else:
  blocked=meta['input_status']!='parsed'
  record={'id':meta['id'],'source_preparation':meta,'pipeline_status':'blocked' if blocked else 'not_run',
          'generation':{'status':'blocked' if blocked else 'not_run','reason':meta.get('blocked_reason') if blocked else 'Campaign in progress; no generated artifact yet'},'artifacts':{}}
 override=root/'review-overrides'/meta['id']/'record.json'
 if override.exists():
  record=json.loads(override.read_text())
  stage=record['display_stage']
  for key in ['source_saved','derived_saved']:
   expected=stage['source_sha256' if key=='source_saved' else 'derived_sha256']
   if hashlib.sha256(Path(stage[key]).read_bytes()).hexdigest()!=expected:raise ValueError('Changed producerrepair artifact '+meta['id'])
 if meta['id'] in supp_rows:
  row=supp_rows[meta['id']];report=json.loads(Path(row['supplemental_report']).read_text())
  actual=Path(row['drawing'])
  if report['status']!='passed' or not report['native_required_profile'] or not report['saved_drawing_passed'] or report['explicit_bulk']['status']!='passed':raise ValueError('Supplement not closed')
  if hashlib.sha256(actual.read_bytes()).hexdigest()!=row['drawing_sha256']:raise ValueError('Supplement artifact changed')
  native=json.loads(Path(row['native_report']).read_text())
  baseline=copy.deepcopy(record)
  record.update(pipeline_status='blocked',generation=baseline['generation'],strict_baseline_record=str(path),
    supplemental_display={'status':'passed','profile':supp['profile'],'report':row['supplemental_report'],
        'strict_source_status':'blocked','original_model_simulation':'unavailable','actual_drawing_sha256':row['drawing_sha256'],
        'same_actual_artifact_reused':supp['same_actual_artifact_reused'],'source_texts_identical_after_crlf_to_lf':supp['source_texts_identical_after_crlf_to_lf'],
        'normalized_source_bytes_identical':supp['normalized_source_bytes_identical'],'new_search_for_alternate':False,
        'source_raw_sha256':row['source_sha256'],'artifact_binding':row['artifact_binding']},
    supplemental_generation=supp_generation['generation'],supplemental_preparation=supp_generation['source_preparation'],
    native_extraction={k:native.get(k,{'status':'not_run'}) for k in ['native','legacy_graph','structure','name_bound','ports','pin_fidelity','inferred_native_boundary']},
    presentation=supp_generation['presentation'],simulation=row['original_model_simulation'],
    artifacts={'drawio':str(actual),'svg':str(actual.with_suffix('.svg')),'png':str(actual.with_suffix('.png')),'native_report':row['native_report']},
    layout_audit={'status':'supplement_inspected_requires_detail','notes':['Complete20MOS including both expandedNOR cells; actualpch25bulk pins visible.','Official primary has NOR abstracts; alternate concept omitsbulk and differs in M10orientation. No full-image ordered-pin identity claim.']})
 if meta['id'] in visual and not record.get('supplemental_display'):
  v=None if record.get('hierarchy_display') else derived_visual.get(meta['id']) if record.get('display_stage') else visual[meta['id']]
  if v is not None:
   drawing=Path(record['artifacts']['drawio']);digest=hashlib.sha256(drawing.read_bytes()).hexdigest()
   expected=v.get('actual_drawio_sha256',(v.get('actual_generated_sha256') or {}).get('drawio'))
   if expected!=digest:raise ValueError('Visual review refers to another artifact '+meta['id'])
   record['layout_audit']={'status':v['visual_status'],'notes':v.get('observations',[]),'limits':v.get('limits',[])}
 if meta['id'] in df and df[meta['id']]['status']=='computed_layout_only':
  actual=Path(record['artifacts']['drawio'])
  if hashlib.sha256(actual.read_bytes()).hexdigest()!=df[meta['id']]['drawing_sha256']:raise ValueError('DF refers to another actualdrawing '+meta['id'])
  record['designer_fidelity']=df[meta['id']]
 if meta['id'] in contexts and contexts[meta['id']]['status']!='passed':
  record['original_source_validation']=contexts[meta['id']]
  record['old_normalized_context_pipeline_status']=record.get('pipeline_status')
  record['pipeline_status']='source_context_revalidation_pending'
 if meta['input_status']!='parsed' and not record.get('supplemental_display'):
  record['layout_audit']={'status':'no_generated_layout_source_blocked','notes':['Actual official image inspected on contact sheet; source is blocked, so no generated-layout comparison is available.']}
 if meta['id'] in validations:
  current=validations[meta['id']];record['current_artifact_validation']=current
  if current.get('native_extraction'):
   record['native_extraction']=current['native_extraction'];record['simulation']=current['simulation'];record['pipeline_status']=current['status']
 record['source_preparation']=meta
 records.append(record)
out={'schema':'n2s.align55.review-composition.v1','snapshot_kind':'progress_only' if args.allow_incomplete else 'completed_review_evidence',
     'meaning':'Display selection with explicit producerrepair and case-scoped structural supplements; immutable strict records remain at strict_run_manifest.',
     'strict_run_manifest':str(root/'RUN_MANIFEST.json'),'strict_source_admission':prepared['summary'],'strict_run_summary':raw['summary'],
     'strict_completed':raw['completed'],'supplemental_results':str(supp_path),'pairs':records}
path=root/('PROGRESS_REVIEW_MANIFEST.json' if args.allow_incomplete else 'FINAL_REVIEW_MANIFEST.json');path.write_text(json.dumps(out,indent=2)+'\n')
print({'manifest':str(path),'strict_completed':raw['completed'],'strict_summary':raw['summary'],'display_records':len(records),
       'producer_repair_records':sum(bool(r.get('display_stage')) for r in records),'type_supplement_records':sum(bool(r.get('supplemental_display')) for r in records)})
