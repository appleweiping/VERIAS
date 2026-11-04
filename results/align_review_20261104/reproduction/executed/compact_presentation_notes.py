"""Compact repeated metadata paragraphs only; keep complete raw/normalized source and all visual XML/media bytes."""
from pathlib import Path
import argparse,json,hashlib,zipfile,copy
from lxml import etree as E
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);ap.add_argument('--run',type=Path,required=True);a=ap.parse_args();base=a.pptx.parent;records={r['id']:r for r in json.loads(a.run.read_text())['pairs']};manifest=json.loads((base/'SLIDE_MANIFEST.json').read_text());sha=lambda b:hashlib.sha256(b).hexdigest();before=a.pptx.read_bytes();backup=base/'evidence/presentation-before-final/full-status-notes-134-before-compaction.pptx';backup.write_bytes(before);ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'};summaries={}
for pid,r in records.items():
 full=base/'cases'/pid/'display-record.original.json';full=full if full.is_file() else base/'cases'/pid/'strict-baseline-record.original.json';g=r.get('supplemental_generation',r.get('generation',{}));v=r.get('current_artifact_validation',{});h=r.get('hierarchy_display',{});s={'id':pid,'pipeline_status':r['pipeline_status'],'strict_source_status':r['source_preparation']['input_status'],'source_scope':r['source_preparation'].get('scope'),'source_sha256':r['source_preparation']['source_sha256'],'source_parse_policy':r['source_preparation'].get('source_parse_policy'),'generation':{k:g[k] for k in ['status','method','arm','selection_profile','tree_heuristic','target','n_unique','budget_status','selected_idx','requested_budget','search_wall_seconds'] if k in g},'current_validation':{k:v[k] for k in ['status','profile','report','saved_report','existing_native_report','drawing_sha256','artifact_binding','disposition','post05_caption_only_derivative'] if k in v},'simulation':r.get('simulation'),'layout_audit':r.get('layout_audit'),'designer_fidelity':{k:r.get('designer_fidelity',{}).get(k) for k in ['status','diagnostic_kind','comparison_scope','visible_scope_note','metrics']},'full_status_relative_path':str(full.relative_to(base)),'full_status_sha256':sha(full.read_bytes())}
 if h:s['hierarchy']={'status':h['status'],'profile':h['verification_profile'],'actual_child_pages':len(h['children']),'document_sha256':h['document_sha256'],'flat_baseline_budget':h['flat_baseline_budget'],'pin_fidelity':h['native']['pin_fidelity'],'source_interface':h['native'].get('source_interface'),'inferred_native_boundary':h['native'].get('inferred_native_boundary')}
 summaries[pid]=json.dumps(s,indent=2)
changed=[];visual_before={};visual_after={};tmp=a.pptx.with_suffix('.compact.tmp');outside_equal=True
with zipfile.ZipFile(a.pptx) as zin,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as zout:
 for info in zin.infolist():
  data=zin.read(info.filename)
  if info.filename.startswith(('ppt/slides/','ppt/media/')):visual_before[info.filename]=sha(data)
  if info.filename.startswith('ppt/notesSlides/notesSlide') and info.filename.endswith('.xml'):
   root=E.fromstring(data)
   for shape in root.findall('.//p:sp',ns):
    ph=shape.find('.//p:ph',ns);body=shape.find('p:txBody',ns)
    if ph is None or ph.get('type')!='body' or body is None:continue
    paragraphs=body.findall('a:p',ns);texts=[''.join(p.itertext()) for p in paragraphs];start=next((i for i,t in enumerate(texts) if t=='Status:'),None);end=next((i for i,t in enumerate(texts) if t=='Visual reference audit (provisional):'),None)
    if start is None or end is None:continue
    pid=next((t.removeprefix('Pair: ') for t in texts if t.startswith('Pair: ')),None)
    if pid not in summaries:raise ValueError('Unbound notes source '+str(pid))
    preserved_before=texts[:start+1]+texts[end:]
    for p in paragraphs[start+1:end]:body.remove(p)
    insert_at=list(body).index(paragraphs[start])+1
    for line in summaries[pid].splitlines()+['']:
     p=E.Element('{'+ns['a']+'}p');r=E.SubElement(p,'{'+ns['a']+'}r');t=E.SubElement(r,'{'+ns['a']+'}t');t.text=line;body.insert(insert_at,p);insert_at+=1
    newtexts=[''.join(p.itertext()) for p in body.findall('a:p',ns)];newend=newtexts.index('Visual reference audit (provisional):');preserved_after=newtexts[:start+1]+newtexts[newend:];assert preserved_before==preserved_after,'Source or presentation notes changed outside status';changed.append({'note_file':info.filename,'id':pid,'paragraphs_before':len(paragraphs),'paragraphs_after':len(newtexts),'all_nonstatus_source_notes_unchanged':True})
   data=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
  zout.writestr(info,data)
  if info.filename.startswith(('ppt/slides/','ppt/media/')):visual_after[info.filename]=sha(data)
assert visual_before==visual_after
tmp.replace(a.pptx);receipt={'old_pptx_sha256':sha(before),'new_pptx_sha256':sha(a.pptx.read_bytes()),'old_full_status_notes_backup':str(backup.relative_to(base)),'all_slide_xml_and_media_entries_byte_identical':True,'visual_entry_count':len(visual_before),'visual_entry_hashes':visual_before,'all_raw_and_normalized_source_notes_unchanged':True,'notes_changed':changed,'meaning':'Repeated fullstatusmetadata replaced with concise currentstatus +relativefullrecord/hash. Every complete originalraw and normalizedsource paragraph, allothernotes and allvisualXML/media preserved.'};(base/'NOTES_COMPACTION_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print('compacted',len(changed),'notes; visualentries identical',len(visual_before),flush=True)
