"""Append final presentation receipts; verify existing artifacts, never execute them."""
from pathlib import Path
import hashlib, json, shutil, zipfile, re, importlib.util
R=Path('/workspace/Netlist2Schematic/results/align_review_20261104')
D=R.parent/'continuation_validation_20261104'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text())
def dump(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
files=['FINAL_PRESENTATION_DELTA.json','NOTES_COMPACTION_RECEIPT.json','PDF_EXPORT_LINEAGE.json','PACKAGING_CHECK.json','FINAL_STATUS_NOTES_RECEIPT.json','CAPTION_PRESENTATION_DELTA.json']
for stem in ['001_045','046_090','091_134']:
 for ext in ['json','md']:files.append(f'evidence/independent_visual_review_{stem}.{ext}')
files += ['evidence/presentation-before-final/independent_visual_review_001_045.original-133.json','evidence/presentation-before-final/independent_visual_review_001_045.original-133.md','evidence/independent_visual_review_001_045_final_binding.json','evidence/independent_visual_review_046_090.initial.json','evidence/independent_visual_review_046_090.initial.md']
extra_sources={f'POST05_CAPTION_INDEPENDENT_REVIEW.{ext}':R.parent.parent/'refine-logs/continuation-20261104'/f'POST05_CAPTION_INDEPENDENT_REVIEW.{ext}' for ext in ['json','md']}
files+=list(extra_sources)
source_path=lambda n:extra_sources.get(n,R/n)
expected={'ALIGN_55_Review.pdf':'039290024b07d4fcf0337509a93d379cf6adf70edee2b083f8434eacc85414f9','ALIGN_55_Review.pptx':'6131bb965a131657c61d7a892ab1f02e912cf0b6400560dda4da40117897c27a'}
for n,h in expected.items():assert sha((R/n).read_bytes())==h,n
before=load(D/'SHA256SUMS.json')
for row in before['files']:
 p=D/row['path'];assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256'],p
receipt_data={n:source_path(n).read_bytes() for n in files}
assert all(not source_path(n).is_symlink() for n in files)
spec=importlib.util.spec_from_file_location('pack',D/'package_evidence.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
findings=[]
for n,b in receipt_data.items():
 for rule,pattern in mod.SENSITIVE.items():
  for match in pattern.finditer(b):findings.append({'file':n,'rule':rule,'line':b[:match.start()].count(b'\n')+1})
assert not findings,findings
Delta=load(R/'FINAL_PRESENTATION_DELTA.json');assert Delta['new_pages']==134 and Delta['old001_045_png_byte_identical']
raster={}
for i in range(1,135):
 p=R/'rendered-pages-final'/f'page-{i:03}.png';assert p.is_file() and not p.is_symlink();raster[i]=sha(p.read_bytes());assert raster[i]==Delta['new_page_hashes'][str(i)]
a=load(R/'evidence/independent_visual_review_001_045.json');binding=load(R/'evidence/independent_visual_review_001_045_final_binding.json')
assert not a['blockers'] and a['viewed_page_count']==45
assert binding['verified_final_pdf_sha256']==expected['ALIGN_55_Review.pdf'] and binding['verified_final_pptx_sha256']==expected['ALIGN_55_Review.pptx']
for row in a['pages']:assert raster[row['page']]==row['raster_sha256']
for row in binding['page_mapping']:assert row['byte_identical'] and raster[row['page']]==row['final_sha256']==row['old_reviewed_sha256']
b=load(R/'evidence/independent_visual_review_046_090.json');c=load(R/'evidence/independent_visual_review_091_134.json')
assert b['blocking_issue_count']==0 and b['covered_pages']==list(range(46,91))
assert not c['blocking_findings'] and [x['page'] for x in c['pages']]==list(range(91,135))
for review in [b,c]:
 for row in review['pages']:assert raster[row['page']]==row['sha256']
assert b['pdf']['sha256']==expected['ALIGN_55_Review.pdf']
assert {Path(x['path']).name:x['sha256'] for x in c['artifacts']}==expected
notes=load(R/'NOTES_COMPACTION_RECEIPT.json');assert notes['visual_entry_count']==420 and notes['new_pptx_sha256']==expected['ALIGN_55_Review.pptx']
parent=R/notes['old_full_status_notes_backup'];assert sha(parent.read_bytes())==notes['old_pptx_sha256']
with zipfile.ZipFile(R/'ALIGN_55_Review.pptx') as cur,zipfile.ZipFile(parent) as old:
 for n,h in notes['visual_entry_hashes'].items():assert sha(cur.read(n))==h and cur.read(n)==old.read(n),n
assert len(notes['visual_entry_hashes'])==420
check=load(R/'PACKAGING_CHECK.json');assert check['passed'] and check['pdf_source_lines']==1263 and check['pdf_source_bbox_overflows']==0
for row in check['independent_review_receipts']:assert sha(receipt_data[row['file']])==row['sha256']
caption=json.loads(receipt_data['POST05_CAPTION_INDEPENDENT_REVIEW.json']); cb=caption['final_presentation_binding'];assert cb['pdf_sha256']==expected['ALIGN_55_Review.pdf'] and cb['pptx_sha256']==expected['ALIGN_55_Review.pptx'] and cb['final_page108_sha256']==raster[108] and cb['viewed_actual_final_page108']
# Snapshot metadata before the append; old raw logs/archives are never changed.
prior=D/'prior_to_final_presentation';prior.mkdir(exist_ok=False)
for n in ['INDEX.json','SHA256SUMS.json','README.md','SOURCE_SELECTION.json','SECRET_SCAN.json']:shutil.copyfile(D/n,prior/n)
rows=load(D/'MEMBERS.json');selection=load(D/'SOURCE_SELECTION.json');secret=load(D/'SECRET_SCAN.json')
added=[]
for n,data in receipt_data.items():
 rel='final_presentation/'+n;p=D/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes(data)
 row={'source':str(source_path(n)),'member':rel,'group':'loose','bytes':len(data),'sha256':sha(data),'selection_reason':'Final134 presentation receipt or independent visual-review lineage; no duplicated images/PDF/PPT'}
 rows['files'].append(row);added.append(row)
 selection['selected'].append({'type':'file','source':str(source_path(n)),'group':'loose','reason':row['selection_reason']})
rows['files'].sort(key=lambda row:(row['group'],row['member']));dump(D/'MEMBERS.json',rows);dump(D/'SOURCE_SELECTION.json',selection)
secret['files']+=len(added);secret['bytes_scanned']+=sum(x['bytes'] for x in added);secret['presentation_append']={'files':len(added),'bytes_scanned':sum(x['bytes'] for x in added),'findings':[],'same_rules_as_base':True};dump(D/'SECRET_SCAN.json',secret)
stage={'schema':'n2s.final-presentation-validation-stage.v1','latest_caption_independent_review':'final_presentation/POST05_CAPTION_INDEPENDENT_REVIEW.json','prior_caption_review':'Earlier exact receipt remains unchanged inside post05_caption_followup.tar.gz; latest loose receipt appends final108 pixel binding','scope':'Receipt-only appendix for final134 presentation; separate from broad Final05 and caption-only producer validation','final_artifacts':expected,'pages':134,'page_png_hashes_verified':134,'first45_byte_identical_to_prior_independently_reviewed_pngs':True,'independent_review_page_ranges':[[1,45],[46,90],[91,134]],'blocking_findings':0,'same_family_review_provisional':True,'readability_limits':'Retain each review receipt\'s small-font overview and official-image/full-pin limitations; no electrical equality is inferred from pixels.','source_notes':{'visual_xml_media_relationship_entries_identical':420,'source_lines':1263,'bbox_overflows':0},'verification_performed':['Existing package delivery hashes unchanged before append','Final PDF/PPT bytes match parent-authorized hashes','All134 actual final PNG hashes match delta receipt and assigned review receipts','All420 selected actual PPT ZIP visual entries equal pre-compaction parent and recorded hashes','Review receipt hashes match current PACKAGING_CHECK','Selected receipt bytes scanned using base credential rules; zero findings'],'copied_receipts':added,'not_copied':['Final PDF/PPT','134 rendered PNGs','Contact sheets and pixel detail images','Whole final49/PDK/NSX packages'],'numeric_or_native_campaign_added':False,'framework_source_edited':False,'prior_metadata':'prior_to_final_presentation','commands':['python results/continuation_validation_20261104/append_presentation.py','python results/continuation_validation_20261104/verify_package.py']}
dump(D/'FINAL_PRESENTATION_STAGE.json',stage)
index=load(D/'INDEX.json');index['final_presentation']={'receipt':'FINAL_PRESENTATION_STAGE.json','receipts_directory':'final_presentation','pages':134,'final_artifact_sha256':expected,'actual_png_hashes_verified':134,'independent_visual_ranges':[[1,45],[46,90],[91,134]],'blocking_findings':0,'same_family_provisional':True,'broad05_not_rerun':True,'numeric_or_native_campaign_added':False,'images_pdf_ppt_duplicated':False,'prior_metadata':'prior_to_final_presentation'}
index['selected_payload']['files']+=len(added);index['selected_payload']['uncompressed_bytes']+=sum(x['bytes'] for x in added);dump(D/'INDEX.json',index)
with (D/'README.md').open('a') as f:f.write('''\n## Final presentation stage\n\n[FINAL_PRESENTATION_STAGE.json](FINAL_PRESENTATION_STAGE.json) binds the final 134-page PDF/PPT to the copied [delta receipt](final_presentation/FINAL_PRESENTATION_DELTA.json), [export lineage](final_presentation/PDF_EXPORT_LINEAGE.json), [notes compaction receipt](final_presentation/NOTES_COMPACTION_RECEIPT.json) and independent visual reviews for [001–045](final_presentation/evidence/independent_visual_review_001_045.json), [046–090](final_presentation/evidence/independent_visual_review_046_090.json) and [091–134](final_presentation/evidence/independent_visual_review_091_134.json). The first45 pages use an explicit [final binding](final_presentation/evidence/independent_visual_review_001_045_final_binding.json) to unchanged reviewed PNG bytes. All134 actual PNG hashes and final PDF/PPT bytes were checked; all420 visual XML/media/relationship entries match the full-notes parent. The packaging receipt records1263 source lines and zero bounding-box overflows.\n\nAll three reviews report zero blocking findings, with their stated overview readability, pixel-only scope and same-family/provisional limits retained. Initial046–090 findings are preserved beside their final closure; the001–045 original133-page receipt is preserved separately, while its latest receipt records both historical and final bindings through unchanged-page bytes. Final artifact hashes: PDF `039290024b07d4fcf0337509a93d379cf6adf70edee2b083f8434eacc85414f9`; PPT `6131bb965a131657c61d7a892ab1f02e912cf0b6400560dda4da40117897c27a`.\n\nThe [latest caption review](final_presentation/POST05_CAPTION_INDEPENDENT_REVIEW.json) adds an actual final108 pixel binding. Its earlier receipt remains unchanged in the post05 archive, whose hash INDEX.post05 continues to record; this loose followup is a separate later snapshot.

Only receipts are appended: no PNG/PDF/PPT duplication, no framework changes, and no new native/numerical campaign. This stage does not relabel Final05 as a later broad regression. [Prior metadata](prior_to_final_presentation/INDEX.json) and its checksum manifest preserve the base package lineage. The existing three evidence archives remain byte-identical. `append_presentation.py` preserves the exact append/verification command; it is one-shot and requires the original presentation files and no existing appended stage.\n''')
shutil.copyfile(Path(__file__),D/'append_presentation.py')
manifest={'scope':before['scope'],'files':[]}
for p in sorted(D.rglob('*')):
 if p.is_symlink():raise ValueError('Symlink in delivery')
 if p.is_file() and p!=D/'SHA256SUMS.json':
  data=p.read_bytes();manifest['files'].append({'path':str(p.relative_to(D)),'bytes':len(data),'sha256':sha(data)})
dump(D/'SHA256SUMS.json',manifest)
print(json.dumps({'added_receipts':len(added),'receipt_bytes':sum(x['bytes'] for x in added),'delivery_files':len(manifest['files'])+1,'total_bytes':sum(x['bytes'] for x in manifest['files'])+(D/'SHA256SUMS.json').stat().st_size,'index_sha256':sha((D/'INDEX.json').read_bytes()),'manifest_sha256':sha((D/'SHA256SUMS.json').read_bytes())},indent=2))
