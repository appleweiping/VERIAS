from pathlib import Path
import argparse,json,hashlib
from pptx import Presentation
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);ap.add_argument('--run',type=Path,required=True);a=ap.parse_args();records={x['id']:x for x in json.loads(a.run.read_text())['pairs']};p=a.pptx.parent/'SLIDE_MANIFEST.json';m=json.loads(p.read_text());prs=Presentation(a.pptx)
for slide,item in zip(prs.slides,m['slides']):
 pid=item.get('pair_id')
 if pid is None:continue
 notes=slide.notes_slide.notes_text_frame;start='\n\nStatus:\n';end='\n\nVisual reference audit (provisional):\n'
 if start in notes.text and end in notes.text:
  head,tail=notes.text.split(start,1);_,tail=tail.split(end,1);notes.text=head+start+json.dumps(records[pid],indent=2)+end+tail
 item['current_artifact_validation']=records[pid].get('current_artifact_validation');item['display_stage']=records[pid].get('display_stage')
 if item['page_kind']=='hierarchy_child' and isinstance(item.get('hierarchy_child'),dict):
  key=item['hierarchy_child']['key'];item['hierarchy_child']=next(x for x in records[pid]['hierarchy_display']['children'] if x['key']==key)
prs.save(a.pptx);p.write_text(json.dumps(m,indent=2)+'\n');(a.pptx.parent/'FINAL_STATUS_NOTES_RECEIPT.json').write_text(json.dumps({'run_manifest':str(a.run),'run_manifest_sha256':hashlib.sha256(a.run.read_bytes()).hexdigest(),'pptx_sha256':hashlib.sha256(a.pptx.read_bytes()).hexdigest(),'slides':len(prs.slides),'meaning':'Latest actualsource/native status JSON only; preserves currenttitles/footers/cropgeometry/raw-source notes.'},indent=2)+'\n');print('notesupdated',len(prs.slides))
