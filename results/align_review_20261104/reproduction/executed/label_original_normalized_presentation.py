"""Data-only final PPT labelling/notes: distinguish original raw from normalized source."""
from pathlib import Path
import argparse,json,hashlib
from pptx import Presentation
import sys
sys.path.insert(0,'/workspace/Netlist2Schematic')
from scripts.make_align_review_slides import short_status
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);ap.add_argument('--run',type=Path,required=True);a=ap.parse_args();manifest_path=a.pptx.parent/'SLIDE_MANIFEST.json';manifest=json.loads(manifest_path.read_text());records={r['id']:r for r in json.loads(a.run.read_text())['pairs']};prs=Presentation(a.pptx);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();receipts=[]
for slide,item in zip(prs.slides,manifest['slides']):
 pid=item.get('pair_id')
 if pid is None:continue
 prep=records[pid]['source_preparation'];raw=Path(prep['source_path']);raw_bytes=raw.read_bytes();raw_text=raw_bytes.decode('utf-8',errors='replace');normalized=prep.get('input_status')=='parsed';scope=str(prep.get('scope',''))
 if normalized:
  title='Normalized selected template' if scope.startswith('official_') else 'Normalized netlist (selected DUT)' if prep.get('top') or scope=='declared_dut' else 'Normalized netlist (whole deck)'
 else:title='Original raw netlist (blocked)'
 for shape in slide.shapes:
  if shape.has_text_frame and shape.text in ['Audited selected template netlist','Audited DUT netlist','Audited netlist (whole deck)','Original netlist (blocked input)']:
   shape.text_frame.paragraphs[0].runs[0].text=title
 for shape in slide.shapes:
  if shape.has_text_frame and shape.text.startswith(('Source hierarchy:', 'Saved/native checks:', 'Strict source:')):
   shape.text_frame.paragraphs[0].runs[0].text=short_status(records[pid])
   for paragraph in shape.text_frame.paragraphs:
    for run in paragraph.runs:
     if records[pid].get('pipeline_status')=='native_external_context_blocked':run.text=run.text.replace('Native structure: failed','Native context: blocked')
     run.text=run.text.replace('Original model/bench unavailable','Original-model simulation unavailable').replace('ngspice: no model/bench','Original-model simulation: unavailable').replace('native_external_context_blocked','external native context blocked')
 # Notes retain both representations, with rawbyte authority and exact displayedsource kind.
 note=slide.notes_slide.notes_text_frame
 prior=note.text.split('\n\nSource representation clarification:\n',1)[0]
 if '\n\nStatus:\n' in prior and '\n\nVisual reference audit (provisional):\n' in prior:
  head,tail=prior.split('\n\nStatus:\n',1)
  _,audit_tail=tail.split('\n\nVisual reference audit (provisional):\n',1)
  prior=head+'\n\nStatus:\n'+json.dumps(records[pid],indent=2)+'\n\nVisual reference audit (provisional):\n'+audit_tail
 note.text=prior
 item['current_artifact_validation']=records[pid].get('current_artifact_validation')
 note.text+='\n\nSource representation clarification:\nDisplayed column: '+('normalized selected source; selection scope='+scope if normalized else 'original raw blocked source')+'\nOriginal selected raw source: '+str(raw)+'\nOriginal raw SHA256: '+sha(raw)+'\nFull original selected raw source (UTF-8 display; originalbytes preserved in package):\n'+raw_text
 item.update(source_display_kind='normalized' if normalized else 'original_raw',original_selected_source=str(raw),original_source_sha256=sha(raw),selected_source_scope=scope)
 receipts.append({'slide':item['slide'],'pair_id':pid,'displayed_source_kind':item['source_display_kind'],'source_title':title,'original_raw_sha256':sha(raw)})
prs.save(a.pptx);manifest['source_representation_postprocessing']='Data-only title labels and full originalraw source notes; frozen generator/source/native code unchanged.';manifest_path.write_text(json.dumps(manifest,indent=2)+'\n');out=a.pptx.parent/'SOURCE_REPRESENTATION_RECEIPT.json';out.write_text(json.dumps({'pptx':str(a.pptx),'pptx_sha256':sha(a.pptx),'pages':receipts,'scope':'Presentation data only; source bytes and generated circuit geometry unchanged.'},indent=2)+'\n');print('source titles/notes clarified',len(receipts))
