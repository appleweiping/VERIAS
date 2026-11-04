"""Recheck actual saved artifacts; never perform placement/search or overwrite originals."""
from pathlib import Path
import json,hashlib,sys,time,datetime,traceback
repo=Path('/workspace/Netlist2Schematic');sys.path[:0]=[str(repo/'src'),str(repo),str(repo/'scripts')]
from n2s.align_inputs import load_prepared,registry_for,source_parse_context,source_parse_policy
from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed
root=Path(__file__).resolve().parent;out=root/'fresh-current-source-replay-05';out.mkdir(exist_ok=True)
prepared=Path('/workspace/n2s-cloud/continuation/source-ground-context/prepared-55-v2/manifest.json');metas=json.loads(prepared.read_text())['pairs']
files=sorted(str(p.relative_to(repo)) for p in (repo/'src/n2s').rglob('*.py'))+['scripts/verify_align_ngspice.py','scripts/verify_align_supplement.py']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hashes():return {f:sha(repo/f) for f in files}
receipt={'schema':'n2s.current-source-saved-native-replay.v1','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_manifest':str(prepared),'source_manifest_sha256':sha(prepared),'source_code_sha256_start':hashes(),'meaning':'No search/reroute; original actual saved drawing/native bytes independently replayed under current original-source policy. Hierarchy and supplemental profiles recorded separately.','pairs':[]}
for meta in metas:
 pid=meta['id']
 if meta['input_status']!='parsed' or pid in ['ex_switched_capacitor_filter','cdb_lfa_non_overlapping_clock_generator','cdb_lfa_switched_capacitor_filter']:continue
 t0=time.perf_counter();record=json.loads((root/pid/'record.json').read_text());drawing=Path(record['artifacts']['drawio']);native=Path(record['native_extraction']['native']['bundle']);before={str(drawing):sha(drawing)}
 for p in sorted(native.rglob('*')):
  if p.is_file():before[str(p)]=sha(p)
 row={'id':pid,'drawing':str(drawing),'drawing_sha256':sha(drawing),'lineage_record':str(root/pid/'record.json'),'source_parse_policy':source_parse_policy(meta),'source_parse_context':source_parse_context(meta),'input_native_sha256':before}
 try:
  c=load_prepared(meta);deck=Path(meta['normalized_path']).read_text();kwargs=dict(source_deck=deck,top=meta.get('top') or c.name,registry=registry_for(meta))
  saved=verify_saved_drawing(c,drawing,out_dir=out/pid/'saved',**kwargs)
  existing=verify_native_bundle(c,native,out_dir=out/pid/'existing-native',boundary_drawing=drawing,**kwargs)
  after={p:sha(p) for p in before};unchanged=before==after
  row.update(status='passed' if saved['drawing']['status']=='passed' and required_structural_checks_passed(saved) and required_structural_checks_passed(existing) and unchanged else 'failed',saved_report=str(out/pid/'saved/report.json'),existing_native_report=str(out/pid/'existing-native/report.json'),original_artifacts_unchanged=unchanged,pin_fidelity=saved['pin_fidelity'],source_receipt=saved['source'])
 except Exception as e:row.update(status='error',error=f'{type(e).__name__}: {e}',traceback=traceback.format_exc())
 row['wall_seconds']=round(time.perf_counter()-t0,3);receipt['pairs'].append(row);receipt['source_code_sha256_end']=hashes();receipt['source_code_unchanged']=receipt['source_code_sha256_start']==receipt['source_code_sha256_end'];receipt['summary']={k:sum(x['status']==k for x in receipt['pairs']) for k in ['passed','failed','error']};(out/'REPLAY_MANIFEST.json').write_text(json.dumps(receipt,indent=2)+'\n');print(pid,row['status'],row['wall_seconds'],flush=True)
receipt['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(out/'REPLAY_MANIFEST.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['summary'], 'source_code_unchanged',receipt['source_code_unchanged'],flush=True)
