from pathlib import Path
import json,hashlib
root=Path('/workspace/Netlist2Schematic/results/align_review_20261104');index=json.loads((root/'CASE_INDEX.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();issues=[];checked=0
for row in index['pairs']:
 for field in ['source','generated','generated_png','hierarchy_document','native_top','native_report','hierarchy_report','supplemental_report','supplemental_source_metadata']:
  link=row.get(field)
  if link and (Path(link).is_absolute() or not (root/link).is_file()):issues.append({'id':row['id'],'field':field,'path':link})
 for ref in row['official_references']:
  if sha(root/ref['file'])!=ref['sha256']:issues.append({'id':row['id'],'kind':'reference_actual_byte_hash'})
 if row.get('generated'):
  record=json.loads((root/'cases'/row['id']/'display-record.original.json').read_text());source=Path(record['artifacts']['drawio'])
  if sha(root/row['generated'])!=sha(source):issues.append({'id':row['id'],'kind':'selected_drawing_copy'})
  checked+=1
for item in json.loads((root/'SHA256SUMS.json').read_text())['files']:
 if sha(root/item['path'])!=item['sha256']:issues.append({'kind':'file_hash','path':item['path']})
report={'passed':not issues,'cases':len(index['pairs']),'actual_generated_copies_checked':checked,'summary':index['summary'],'issues':issues,'scope':'Relative links, copied actualselected drawing/reference bytes andcompletehashmanifest; source/native electricalacceptance comes from independent copiedreports, notthischeck.'};(root/'PACKAGING_CHECK.json').write_text(json.dumps(report,indent=2)+'\n');print(report);raise SystemExit(bool(issues))
