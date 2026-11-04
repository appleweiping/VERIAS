from pathlib import Path
import json,hashlib,sys
repo=Path('/workspace/Netlist2Schematic');sys.path[:0]=[str(repo/'src'),str(repo)]
from n2s.designer_fidelity import load_reference,layout_from_drawio,score
def serializable(value):
 if isinstance(value,set):return sorted(value)
 raise TypeError(type(value).__name__)
root=Path(__file__).resolve().parent
run=json.loads((root/'RUN_MANIFEST.json').read_text());out=[]
supp_path=Path('/workspace/n2s-cloud/continuation/source-ground-context/FINAL_SUPPLEMENTAL_RESULTS.json');supp={r['id']:r for r in json.loads(supp_path.read_text())['rows']} if supp_path.exists() else {}
for baseline in run['pairs']:
 record_path=root/'review-overrides'/baseline['id']/'record.json'
 record=json.loads(record_path.read_text()) if record_path.exists() else baseline
 if baseline['id'] in supp:
  record=dict(record,artifacts={'drawio':supp[baseline['id']]['drawing']})
 drawing=Path(record.get('artifacts',{}).get('drawio',''))
 ann=repo/'data/align_pairs/annotations'/f"{record['id']}.json"
 recipe=repo/'data/align_pairs/inputs'/f"{record['id']}.sp"
 rec={'id':record['id'],'pipeline_status':record.get('pipeline_status'),'scope':'layout-only comparison against existing adjudicated official annotation and its historical generation-recipe net membership; not a named-pin/bulk/model certificate','comparison_scope':'requires source/annotation scope review','source_scope':record['source_preparation'].get('scope'),'source_device_count':record['source_preparation'].get('n_devices'),'annotation':str(ann),'reference_recipe':str(recipe),'drawing':str(drawing)}
 if record.get('hierarchy_display'):
  rec['comparison_scope']='explicit source top hierarchy vs official macro annotation; source leaves retained in child implementation; no optimizer-only flat/hierarchy comparison'
 if baseline['id'] in supp:
  rec['supplemental_status']='passed';rec['comparison_scope']='strict source blocked; supplemental whole20MOS vs official12MOS+2NOR abstraction; alternative figure also omits bulk and differs in M10orientation'
 if not drawing.is_file():rec['status']='no_generated_artifact';out.append(rec);continue
 rec['drawing_sha256']=hashlib.sha256(drawing.read_bytes()).hexdigest()
 try:
  ref=load_reference(ann,netlist=recipe)
  metrics=score(layout_from_drawio(drawing,rails=ref.rails),ref)
  raw=json.loads(ann.read_text())
  rec.update(status='computed_layout_only',metrics=metrics,reference_mapping={'subckts':ref.subckts,'merges':ref.merges,'abstract_kinds':ref.abstract_kinds},annotation_sha256=hashlib.sha256(ann.read_bytes()).hexdigest(),reference_recipe_sha256=hashlib.sha256(recipe.read_bytes()).hexdigest(),reference_abstractions=raw.get('abstract_symbols',[]),reference_topology_differences=raw.get('topology_differences',[]),reference_confidence_notes=raw.get('confidence_notes',[]))
 except Exception as e:rec.update(status='reference_context_unavailable',error=f'{type(e).__name__}: {e}')
 if rec['id']=='cdb_lfa_non_overlapping_clock_generator':
  rec.update(diagnostic_kind='historical-reference-recipe-conditioned layout diagnostic',visible_scope_note='DF covers ten source-defined gate macros; port-side uses the historical seven-port wrapper, not a source-formal-interface equivalence claim.')
 if rec['id'] in supp:
  rec.update(diagnostic_kind='centroid/abstraction-mapped layout diagnostic',visible_scope_note='DF maps twenty transistor leaves to fourteen reference items, including two NOR centroids; not a same-object optimization gain.')
 if rec['id']=='cdb_lfa_switched_capacitor_filter':
  rec.update(diagnostic_kind='reference-core-only layout diagnostic',visible_scope_note='DF reference covers the SC core; the actual whole source also retains bench/context devices.')
 out.append(rec)
(root/'ACTUAL_DF_LAYOUT_ONLY.json').write_text(json.dumps({'meaning':'Existing DF implementation only; all terms/coverage exposed; source scope review and actual pixels/native gates remain separate. No aggregate superiority or full-pin proof claim.','pairs':out},indent=2,default=serializable)+'\n')
print([(r['id'],r['status'],(r.get('metrics') or {}).get('DF'),(r.get('metrics') or {}).get('coverage')) for r in out])
