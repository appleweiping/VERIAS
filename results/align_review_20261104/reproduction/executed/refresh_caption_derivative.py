"""Replace all root-derived presentation assets by the verified caption-only derivative."""
from pathlib import Path
import argparse,json,hashlib,xml.etree.ElementTree as ET
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
import cairosvg
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);ap.add_argument('--artifact-dir',type=Path,required=True);a=ap.parse_args();base=a.pptx.parent;mp=base/'SLIDE_MANIFEST.json';m=json.loads(mp.read_text());prs=Presentation(a.pptx);pid='cdb_lfa_switched_capacitor_filter';new=a.artifact_dir/'pages/top.svg';newpng=new.with_suffix('.png');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();old_svg=None;changed=[]
for slide,item in zip(prs.slides,m['slides']):
 if item['pair_id']!=pid:continue
 replacement=None;artifact=None
 if item['page_kind'] in ['comparison','source_continuation']:
  replacement=newpng;item['generated']=str(newpng);artifact='complete actual root'
 elif item['page_kind']=='hierarchy_view':
  view=item['hierarchy_view'];v=view['viewport'];root=ET.fromstring(new.read_text());root.set('viewBox',' '.join(map(str,v)));root.set('width',str(v[2]));root.set('height',str(v[3]));replacement=base/'slide-assets'/f"caption_derivative_{view['name'].replace(' ','_')}.png";scale=min(4560/v[2],1875/v[3]);cairosvg.svg2png(bytestring=ET.tostring(root),write_to=str(replacement),output_width=round(v[2]*scale),background_color='white');view.update(source_svg=str(new),source_svg_sha256=sha(new),source_drawio=str(new.with_suffix('.drawio')),source_drawio_sha256=sha(new.with_suffix('.drawio')),rendered_image=str(replacement),rendered_image_sha256=sha(replacement));artifact='explicit root partial view'
 elif item['page_kind']=='generated_detail' and Path(item['source_svg']).name=='top.svg':
  old_svg=item['source_svg'];v=item['viewport'];root=ET.fromstring(new.read_text());root.set('viewBox',' '.join(map(str,v)));root.set('width',str(v[2]));root.set('height',str(v[3]));replacement=base/'slide-assets'/f"caption_derivative_root_detail_{item['slide']:03}.png";scale=min(4560/v[2],1875/v[3]);cairosvg.svg2png(bytestring=ET.tostring(root),write_to=str(replacement),output_width=round(v[2]*scale),background_color='white');item.update(source_svg=str(new),source_svg_sha256=sha(new),detail_image=str(replacement));artifact='root detail viewport'
 if replacement is not None:
  picture=next(s for s in slide.shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE);pos=(picture.left,picture.top,picture.width,picture.height)
  # Comparison has generated then official; the first picture is the generated one.
  slide.shapes._spTree.remove(picture._element);slide.shapes.add_picture(str(replacement),pos[0],pos[1],width=pos[2],height=pos[3]);changed.append({'slide':item['slide'],'kind':artifact,'replacement_sha256':sha(replacement)})
  slide.notes_slide.notes_text_frame.text+='\n\nCaption-only actual-artifact derivative:\n'+json.dumps({'artifact_dir':str(a.artifact_dir),'source_svg_sha256':sha(new),'source_drawio_sha256':sha(new.with_suffix('.drawio')),'change':'xi0 vbiasn decorative caption anchor244.4,152; physicalpins/body/wires/electricalattrs unchanged; parent03 preserved.','viewport':item.get('viewport') or item.get('hierarchy_view',{}).get('viewport')},indent=2)
prs.save(a.pptx);m['caption_derivative']={'artifact_dir':str(a.artifact_dir),'svg_sha256':sha(new),'drawio_sha256':sha(new.with_suffix('.drawio')),'affected_assets':changed};mp.write_text(json.dumps(m,indent=2)+'\n');(base/'CAPTION_PRESENTATION_DELTA.json').write_text(json.dumps({'actual_derivative':str(a.artifact_dir),'source_geometry_electrical_changes':False,'caption_svg_sha256':sha(new),'affected_assets':changed,'meaning':'All complete-root/partial-root/rootdetail images rerendered from newactualSVG; no substitutedpartialsourceproof.'},indent=2)+'\n');print('caption assets updated',len(changed),[x['slide'] for x in changed])
