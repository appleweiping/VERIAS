"""Measured PDF monospace source bounds and reopened PPT/manifest contracts."""
from pathlib import Path
import argparse,json,subprocess,xml.etree.ElementTree as ET,hashlib,collections
from pptx import Presentation
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);a=ap.parse_args();ppt=a.pptx;pdf=ppt.with_suffix('.pdf');manifest=ppt.parent/'SLIDE_MANIFEST.json';m=json.loads(manifest.read_text());prs=Presentation(ppt);xml=ET.fromstring(subprocess.check_output(['pdftohtml','-i','-xml','-hidden','-stdout',str(pdf)],stderr=subprocess.DEVNULL));fonts={};pages=[];issues=[]
for page,item in zip(xml.findall('page'),m['slides']):
 for f in page.findall('fontspec'):fonts[f.get('id')]=f.get('family','')
 scale=float(page.get('width'))/16;source=[]
 for text in page.findall('text'):
  if 'DejaVuSansMono' not in fonts.get(text.get('font'),''):continue
  left,top,width,height=[float(text.get(k)) for k in ['left','top','width','height']];entry={'left_in':left/scale,'top_in':top/scale,'right_in':(left+width)/scale,'bottom_in':(top+height)/scale,'text':''.join(text.itertext())};source.append(entry)
  if left/scale<.39 or (left+width)/scale>5.21 or (top+height)/scale>7.90:issues.append({'slide':item['slide'],'kind':'source_bbox_overflow',**entry})
 if item['page_kind'] in ['comparison','source_continuation'] and len(source)!=item['source_lines']:issues.append({'slide':item['slide'],'kind':'source_line_count','pdf_lines':len(source),'manifest_lines':item['source_lines']})
 pages.append({'slide':item['slide'],'kind':item['page_kind'],'source_lines':len(source),'source_bounds':source})
if len(prs.slides)!=len(m['slides']) or len(xml.findall('page'))!=len(m['slides']):issues.append({'kind':'slide_count_mismatch'})
for slide,item in zip(prs.slides,m['slides']):
 if item['pair_id'] is not None and 'Full displayed netlist:' not in slide.notes_slide.notes_text_frame.text:issues.append({'slide':item['slide'],'kind':'missing_full_source_notes'})
report={'pptx':str(ppt),'pdf':str(pdf),'pptx_sha256':hashlib.sha256(ppt.read_bytes()).hexdigest(),'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'slides':len(prs.slides),'page_kind_counts':dict(collections.Counter(z['page_kind'] for z in m['slides'])),'total_pdf_source_lines':sum(len(p['source_bounds']) for p in pages),'issues':issues,'passed':not issues,'pages':pages,'scope':'Source pagination/PDF bounding boxes and note presence; no self-approval of schematic equivalence or overall visual quality.'};out=ppt.parent/'RENDER_CONTRACT.json';out.write_text(json.dumps(report,indent=2)+'\n');print({k:report[k] for k in ['slides','page_kind_counts','total_pdf_source_lines','passed','issues']});raise SystemExit(bool(issues))
