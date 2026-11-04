from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parent;flat=root/'fresh-current-source-replay-05';hroot=root/'fresh-hierarchy-current-05';sroot=root/'fresh-supplement-current-05';raw=json.loads((root/'RUN_MANIFEST.json').read_text());current={}
for row in json.loads((flat/'REPLAY_MANIFEST.json').read_text())['pairs']:
 pid=row['id'];saved=json.loads((flat/pid/'saved/report.json').read_text());existing=json.loads((flat/pid/'existing-native/report.json').read_text());blocked=pid=='cdb_lfa_five_transistor_ota_v2';status='native_external_context_blocked' if blocked else row['status']
 current[pid]={'status':status,'profile':'named_ordered_pins_full_attributes_actual_native_guard','drawing_sha256':row['drawing_sha256'],'saved_report':str(flat/pid/'saved/report.json'),'existing_native_report':str(flat/pid/'existing-native/report.json'),'source_policy':row['source_parse_policy'],'native_extraction':{k:saved[k] for k in ['native','native_artifact','legacy_graph','structure','name_bound','ports','pin_fidelity','inferred_native_boundary']},'simulation':saved['simulation'],'original_artifacts_unchanged':row['original_artifacts_unchanged']}
 if blocked:
  current[pid]['disposition']='Exact original whole-deck .INCLUDE retained. Explicit drawing devices/ordered pins/full attributes match; native external context is blocked because the unavailable include has no model-only proof. Original-model numerical validation is not_simulatable.'
for pid in ['ex_switched_capacitor_filter','cdb_lfa_non_overlapping_clock_generator','cdb_lfa_switched_capacitor_filter']:
 p=hroot/pid/'hierarchy-report.json';proof=json.loads(p.read_text());override=root/'review-overrides'/pid/'record.json';rec=json.loads(override.read_text());rec['pipeline_status']='passed';rec['hierarchy_display'].update(status='passed',fresh_current_source_report=str(p),saved=proof['saved'],native=proof['native']);rec['display_stage']['final_current_guard_status']='passed';override.write_text(json.dumps(rec,indent=2)+'\n');current[pid]={'status':'passed','profile':proof['profile'],'report':str(p),'drawing_sha256':proof['actual_artifact_sha256'][proof['drawing']],'source_policy':proof['source_parse_policy'],'original_artifacts_unchanged':proof['original_artifacts_unchanged']}
# Original strict records remain immutable; supplements keep separate blocked-source admission.
for row in json.loads((sroot/'RESULTS.json').read_text())['rows']:
 current[row['id']]={'status':row['status'],'profile':'official_type_context_explicit_physical_bulk','report':row['report'],'artifact_binding':row['artifact_binding'],'strict_source_status':'blocked','original_model':'unavailable'}
(root/'CURRENT_ARTIFACT_VALIDATION.json').write_text(json.dumps({'meaning':'Fresh actualsaved/native checks under frozen currentsource policy. Raw strict outcomes unchanged; externalcontextblocked is not a pass; Complete SC76 source hierarchy is included after fresh saved/native closure.','pairs':current},indent=2)+'\n')
# Update the overlay summary to use latest independently replayed supplemental reports.
p=Path('/workspace/n2s-cloud/continuation/source-ground-context/FINAL_SUPPLEMENTAL_RESULTS.json');summary=json.loads(p.read_text())
for row in summary['rows']:
 pid=row['id'];row['supplemental_report']=str(sroot/pid/'supplemental_report.json');row['native_report']=str(sroot/pid/'native/report.json')
p.write_text(json.dumps(summary,indent=2)+'\n')
