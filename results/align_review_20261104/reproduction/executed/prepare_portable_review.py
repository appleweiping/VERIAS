"""Copy current actual evidence into a portable, hash-indexed review directory.

SC benchmark selected slot stays pending until its complete wired hierarchy is accepted.
Raw reports are copied verbatim; execution paths inside forensic reports are not rewritten.
"""
from pathlib import Path
import json,shutil,hashlib,datetime,subprocess
repo=Path('/workspace/Netlist2Schematic');root=Path(__file__).resolve().parent;dest=repo/'results/align_review_20261104';dest.mkdir(parents=True,exist_ok=True)
original=json.loads((repo/'data/align_pairs/manifest.json').read_text());prepared_path=Path('/workspace/n2s-cloud/continuation/source-ground-context/prepared-55-v2/manifest.json');prepared=json.loads(prepared_path.read_text());metas={r['id']:r for r in prepared['pairs']};records={r['id']:r for r in json.loads((root/'FINAL_REVIEW_MANIFEST.json').read_text())['pairs']};flat=root/'fresh-current-source-replay-05';hier=root/'fresh-hierarchy-current-05';supp=root/'fresh-supplement-current-05';pending='cdb_lfa_switched_capacitor_filter';rows=[]
def copy(src,rel):
 src=Path(src);target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
 if src.is_dir():shutil.copytree(src,target,dirs_exist_ok=True)
 else:shutil.copyfile(src,target)
 return str(target.relative_to(dest))
def dump(rel,value):
 path=dest/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2)+'\n');return str(path.relative_to(dest))
copy(repo/'data/align_pairs/manifest.json','inputs/manifest.json');copy(prepared_path,'evidence/STRICT_INPUT_MANIFEST.original.json');copy(root/'RUN_MANIFEST.json','evidence/RAW_STRICT_RUN_MANIFEST.original.json');copy(root/'RUN_ENVIRONMENT.json','evidence/RUN_ENVIRONMENT.json');copy(root/'OLD_DECK_UNCHANGED_CHECK.json','evidence/OLD_DECK_UNCHANGED_CHECK.json');copy(root/'SLIDE_CODE_FREEZE.json','evidence/SLIDE_CODE_FREEZE.json')
for filename in ['ACTUAL_VISUAL_REVIEW.json','ACTUAL_DF_LAYOUT_ONLY.json','DF_SCOPE_POLICY.json','FINAL_REFERENCE_PRESENTATION_AUDIT.json','SOURCE_CONTEXT_REVALIDATION.json']:
 copy(root/filename,'evidence/'+filename)
copy(repo/'data/align_pairs/context/clocked_comparator_official_schema_v1.json','inputs/context/clocked_comparator_official_schema_v1.json')
for pair in original['pairs']:
 pid=pair['id'];case=Path('cases')/pid;meta=metas[pid];rec=records[pid];original_dir=repo/'data/align_pairs'/pid
 source_files={pair['primary_netlist']}|{x['file'] for x in pair.get('netlists',[])}|{meta.get('source_file',pair['primary_netlist'])};source_links=[]
 for name in sorted(source_files):
  path=original_dir/name
  if path.is_file():source_links.append(copy(path,Path('inputs')/pid/name))
 refs=[]
 for image in pair['images']:refs.append({'file':copy(original_dir/image['file'],Path('inputs')/pid/image['file']),'sha256':hashlib.sha256((original_dir/image['file']).read_bytes()).hexdigest(),'upstream':image})
 normalized=Path(meta.get('normalized_path',''))
 source=copy(normalized,case/'source/normalized.sp') if normalized.is_file() else None
 dump(case/'source/prepared_metadata.original.json',meta)
 row={'id':pid,'strict_input_status':meta['input_status'],'source_kind':'normalized' if source else 'original_raw','original_source':str(Path('inputs')/pid/meta.get('source_file',pair['primary_netlist'])),'normalized_source':source,'source':source,'original_source_files':source_links,'official_references':refs,'generated':None,'native_status':'not_run','scope':'Original models/bench not validated; layout/DF is not full official-image pin proof.','candidate_scope':rec.get('generation',{})}
 dump(case/'strict-baseline-record.original.json',json.loads((root/pid/'record.json').read_text()))
 if pid==pending and not rec.get('hierarchy_display'):
  row.update(display_status='pending_complete_wired_hierarchy',native_status='pending_final_selected_artifact',layout_status='raw1/24 all-label baseline retained; final hierarchy pending')
  baseline=root/pid
  for name in ['schematic.drawio','schematic.svg','schematic.png','search.json','record.json']:
   if (baseline/name).exists():copy(baseline/name,case/'lineage/raw-flat'/name)
  rows.append(row);continue
 if rec.get('supplemental_display'):
  supplemental_meta=next(x for x in json.loads(Path('/workspace/n2s-cloud/continuation/source-ground-context/supplement-v2/manifest.json').read_text())['pairs'] if x['id']==pid)
  row['supplemental_source_metadata']=dump(case/'source/supplemental_prepared_metadata.original.json',supplemental_meta)
  row['profile']='original_source_ground_v1_official_type_context_explicit_physical_bulk'
  actual=Path(rec['artifacts']['drawio']);row['display_status']='strict_blocked_supplemental_structural_pass'
  source_report=supp/pid/'supplemental_report.json';report=json.loads(source_report.read_text())
  if report['status']!='passed':raise ValueError('Supplement report failed '+pid)
  row['native_status']='passed';row['supplemental_report']=copy(source_report,case/'reports/supplemental_report.json');copy(supp/pid/'native',case/'native/current-saved-export');row['native_report']=str(case/'native/current-saved-export/report.json');row['candidate_scope']=rec['supplemental_generation'];row['strict_input_status']='blocked'
 elif rec.get('hierarchy_display'):
  proof=Path(rec['hierarchy_display'].get('fresh_current_source_report',str(hier/pid/'hierarchy-report.json')));report=json.loads(proof.read_text())
  if report['status']!='passed' or not report['original_artifacts_unchanged']:raise ValueError('Hierarchy not closed '+pid)
  row.update(profile=report['profile'],display_status='source_hierarchy_structural_pass',native_status='passed',hierarchy_report=copy(proof,case/'reports/hierarchy-report.json'))
  h=rec['hierarchy_display'];page_dir=Path(h['document']).parent;native_dir=Path(h['native_top']).parent;copy(page_dir,case/'generated/pages');copy(native_dir,case/'native/actual-hierarchy');row['generated']=str(case/'generated/pages/top.drawio');row['generated_png']=str(case/'generated/pages/top.png');row['hierarchy_document']=str(case/'generated/pages/hierarchy.drawio');row['native_top']=str(case/'native/actual-hierarchy/top.sch')
  for name in ['schematic.drawio','schematic.svg','schematic.png','search.json','record.json']:
   p=root/pid/name
   if p.exists():copy(p,case/'lineage/raw-flat'/name)
  row['layout_status']=rec.get('layout_audit',{}).get('status','not_reviewed');rows.append(row);dump(case/'display-record.original.json',rec);continue
 elif meta['input_status']=='parsed':
  proof=flat/pid/'saved/report.json';report=json.loads(proof.read_text());existing=json.loads((flat/pid/'existing-native/report.json').read_text());guard=report.get('native_artifact',{})
  if pid=='cdb_lfa_five_transistor_ota_v2':
   issue='\n'.join(guard.get('issues',[]))
   if 'unsupported context .INCLUDE /project/design-kits/OpenSource_PDKs/ASAP_7nm/' not in issue:raise ValueError('Unexpected context failure '+issue)
   row.update(display_status='drawing_matched_native_external_context_blocked',native_status='external_context_blocked',external_context_disposition='Exact original whole-deck include retained; no model-only proof; no original-model simulation. Explicit drawing roles/attributes pass; complete native-context gate blocked.')
  else:
   from sys import path
   path[:0]=[str(repo/'src'),str(repo/'scripts')]
   from verify_align_ngspice import required_structural_checks_passed
   if report['drawing']['status']!='passed' or not required_structural_checks_passed(report) or not required_structural_checks_passed(existing):raise ValueError('Flat failed '+pid)
   row.update(display_status='saved_native_structural_pass',native_status='passed')
  row['profile']='named_ordered_pins_full_attributes_actual_native_file_guard';row['native_report']=copy(proof,case/'reports/current-saved-native.json');copy(flat/pid/'saved',case/'native/current-saved-export');copy(flat/pid/'existing-native',case/'reports/existing-native-replay');original_native=Path(json.loads((root/pid/'record.json').read_text())['native_extraction']['native']['bundle']);copy(original_native,case/'native/original-export');actual=Path(rec['artifacts']['drawio'])
 else:
  row.update(display_status='source_blocked_no_generated_artifact',native_status='not_run',layout_status='no generated layout (source blocked)');rows.append(row);continue
 for ext in ['drawio','svg','png']:copy(actual.with_suffix('.'+ext),case/'generated'/('schematic.'+ext))
 row['generated']=str(case/'generated/schematic.drawio');row['generated_png']=str(case/'generated/schematic.png');row['layout_status']=rec.get('layout_audit',{}).get('status','not_reviewed');row['designer_fidelity']=rec.get('designer_fidelity',{})
 generation_dir=actual.parent
 for name in ['selected.drawio','selected_normalized.drawio','candidates.json','row.json','search.json']:
  if (generation_dir/name).exists():copy(generation_dir/name,case/'selection-lineage'/name)
 selected=rec.get('supplemental_generation',rec.get('generation',{})).get('selected_idx')
 if selected is not None:
  path=generation_dir/f'cand_{selected:03}.drawio'
  if path.exists():copy(path,case/'selection-lineage'/path.name)
 dump(case/'display-record.original.json',rec);rows.append(row)
summary={'source_admission':prepared['summary'],'raw_strict_summary':json.loads((root/'RUN_MANIFEST.json').read_text())['summary'],'native_passed':sum(x['native_status']=='passed' for x in rows),'native_external_context_blocked':sum(x['native_status']=='external_context_blocked' for x in rows),'pending_final_selected_artifact':sum(x['native_status']=='pending_final_selected_artifact' for x in rows),'source_blocked_no_generated_artifact':sum(x['display_status']=='source_blocked_no_generated_artifact' for x in rows)}
dump('CASE_INDEX.json',{'schema':'n2s.portable.align55.review.v1','status':'current_evidence_complete_render_review_pending','updated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'summary':summary,'paths_are_relative_to':'this review directory','raw_reports':'Copied verbatim; absolute execution paths inside forensic reports are historical. All deliverables are reachable through these relative index paths.','pairs':rows})
lines=['# ALIGN55 actual evidence review','', 'Status: all final selected artifacts have current source/native evidence. The final PPT/PDF and rendered-page reviews are being assembled.','', 'Source admission and raw campaign outcomes are preserved separately from current artifact checks. Original-model numerical validation is unavailable. The synthetic SKY130 witness is a separate appendix.','', '| Case | Strict input | Current display/native | Original source / normalized | Actual drawing |','|---|---|---|---|---|']
for row in rows:
 source=f"[original raw]({row['original_source']})"+(f" / [normalized]({row['normalized_source']})" if row['normalized_source'] else '');drawing=f"[draw.io]({row['generated']})" if row['generated'] else 'pending' if row['id']==pending else '—';lines.append(f"| {row['id']} | {row['strict_input_status']} | {row['display_status']} / {row['native_status']} | {source} | {drawing} |")
(dest/'README.md').write_text('\n'.join(lines)+'\n')
files=[]
for p in sorted(dest.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.json':files.append({'path':str(p.relative_to(dest)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
dump('SHA256SUMS.json',{'meaning':'Relative file paths; actual bytes, no acceptance inferred from a checksum.','files':files});print(dest,summary,'bytes',sum(x['bytes'] for x in files),flush=True)
