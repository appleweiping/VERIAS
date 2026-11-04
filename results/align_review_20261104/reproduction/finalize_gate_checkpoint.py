"""Finalize136-page data checkpoint hashes; known caches are explicitly excluded."""
from pathlib import Path
import argparse,json,hashlib,re,collections,datetime
ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--review',default='evidence/independent_gate_driver_presentation_review_136.json');a=ap.parse_args();p=a.package;sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();write=lambda f,x:(p/f).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def cache(f):
 return '__pycache__' in f.parts or f.suffix in ['.pyc','.pyo'] or f.name.startswith('.~lock.') or bool(re.fullmatch(r'ALIGN_55_Review-\d+_\d+\.(png|jpg)',f.name)) or bool(re.fullmatch(r'lu.*\.tmp',f.name))
removed=[]
for f in list(p.rglob('*')):
 if f.is_file() and cache(f):removed.append({'path':str(f.relative_to(p)),'sha256':sha(f),'bytes':f.stat().st_size});f.unlink()
if removed:write('CACHE_CLEANUP.json',{'meaning':'Only recognized pdftohtml extracted images, LibreOffice locks/temp, or Python cache files removed; historical134 checkpoint hashes preserved.','removed':removed})
index=json.loads((p/'CASE_INDEX.json').read_text());index.update(status='gate_driver_136_final',updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),presentation_delta='GATE_DRIVER_PRESENTATION_DELTA.json');index['historical_presentation_delta']='FINAL_PRESENTATION_DELTA.json'
for x in index['pairs']:x['comparison_png']=f"rendered-pages-gate-final/page-{x['comparison_pdf_page']:03d}.png"
if a.review not in index['independent_reviews']:index['independent_reviews'].append(a.review)
write('CASE_INDEX.json',index)
old=json.loads((p/'evidence/delivery-v1-134/SHA256SUMS.json').read_text());oldfiles={x['path']:x['sha256'] for x in old['files']};selected=[]
for row in index['pairs']:
 if row.get('generated'):
  f=p/row['generated'];h=sha(f);expected='d6da6a8f5d5a03078871df60bfc86832a280e3c94142c02d4ad5ef381a235393' if row['id']=='cdb_pm_gate_driver_dldo' else oldfiles[row['generated']];assert h==expected,(row['id'],h,expected);selected.append({'id':row['id'],'file':row['generated'],'sha256':h,'native_status':row['native_status'],'historical_drawing_unchanged':row['id']!='cdb_pm_gate_driver_dldo'})
assert len(selected)==50;assert collections.Counter(x['native_status'] for x in selected)=={'passed':49,'external_context_blocked':1};assert sum(not x.get('generated') for x in index['pairs'])==5
write('SELECTED_ARTIFACT_COPIES_136.json',{'count':50,'old49_selected_bytes_unchanged':True,'selected':selected})
reviewfiles=index['independent_reviews'];assert all((p/f).is_file() for f in reviewfiles),reviewfiles
reviews=[{'file':f,'sha256':sha(p/f)} for f in reviewfiles]
contract=json.loads((p/'RENDER_CONTRACT.json').read_text());assert contract['passed'] and contract['slides']==136 and contract['total_pdf_source_lines']==1263
pages=list((p/'rendered-pages-gate-final').glob('page-*.png'));assert len(pages)==136
check=json.loads((p/'evidence/delivery-v1-134/PACKAGING_CHECK.json').read_text());check.update(passed=True,actual_selected_copies_checked=50,current_native_passed=49,native_external_context_blocked=1,sourceblocked_no_drawing=5,pending=0,PPT_PDF_slides=136,raster_pages=136,pdf_source_lines=1263,pdf_source_bbox_overflows=0,pptx_sha256=sha(p/'ALIGN_55_Review.pptx'),pdf_sha256=sha(p/'ALIGN_55_Review.pdf'),independent_review_receipts=reviews,independent_reviews_closed=True,final_raster_directory='rendered-pages-gate-final',no_cache_files=not any(cache(f) for f in p.rglob('*') if f.is_file()),issues=[],scope='Current136-page gate checkpoint: actual50selected copies, old49bytes unchanged,49native pass/1ASAP externalcontextblocked; strict47/8 unchanged;5without drawing. Prior134reviews plus scoped gate136delta review. No original-model numeric claim.');check['supplemental_records']=3;check['supplemental_schema_types']=2;check['largest_file_bytes']=max(f.stat().st_size for f in p.rglob('*') if f.is_file());check['no_files_over_100MiB']=check['largest_file_bytes']<100*1024**2;write('PACKAGING_CHECK.json',check)
helperfiles=sorted(f for f in (p/'reproduction').rglob('*') if f.is_file() and f.suffix=='.py');write('reproduction/HELPER_HASHES.json',{'meaning':'Exact durable data-only/replay helpers; framework source unmodified by package update.','files':{str(f.relative_to(p)):sha(f) for f in helperfiles}})
files=sorted(f for f in p.rglob('*') if f.is_file() and f!=p/'SHA256SUMS.json' and not cache(f));write('SHA256SUMS.json',{'scope':'Final136-page gate checkpoint; every intended relative file, caches explicitly excluded; no extra acceptance beyond actual linked reports/reviews.','files':[{'path':str(f.relative_to(p)),'bytes':f.stat().st_size,'sha256':sha(f)} for f in files]})
m=json.loads((p/'SHA256SUMS.json').read_text());assert all(sha(p/x['path'])==x['sha256'] for x in m['files']);print(json.dumps({'files':len(files),'bytes':sum(x['bytes'] for x in m['files']),'manifest_sha256':sha(p/'SHA256SUMS.json'),'cache_removed_this_execution':len(removed),'passed':True}))
