"""Data-only overlap/child-scope/M1-caption repair; actual schematic bytes stay unchanged."""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import argparse,json,hashlib,math,re,sys,xml.etree.ElementTree as ET
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches
sys.path[:0]=['/workspace/Netlist2Schematic/src','/workspace/Netlist2Schematic']
from n2s.display import scene_from_drawio,text_box
import cairosvg
ap=argparse.ArgumentParser();ap.add_argument('pptx',type=Path);a=ap.parse_args();base=a.pptx.parent;mp=base/'SLIDE_MANIFEST.json';manifest=json.loads(mp.read_text());prs=Presentation(a.pptx);slides=manifest['slides'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();selector='cell_7ef94ba43fc8f5c0e612.svg';indices=[i for i,p in enumerate(slides) if p.get('source_svg','').endswith(selector) and p['page_kind']=='generated_detail']
assert len(indices)==3,'Expected immutable original three-tile clock group'
source=Path(slides[indices[0]]['source_svg']);svg=ET.fromstring(source.read_text());x0,y0,width,height=map(float,svg.get('viewBox').split());tw=slides[indices[0]]['viewport'][2];th=height;g=next(c for c in svg if c.tag.endswith('g'));tr=[float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?',g.get('transform','translate(0,0)'))];tx,ty=tr[:2];scene=scene_from_drawio(source.with_suffix('.drawio').read_text());owners={}
for cell in scene.texts:
 if cell.dev and cell.id in scene.bodies:
  box=text_box(cell);body=scene.bodies[cell.id]
  if box:owners[cell.dev]=[min(box[0],body[0])+tx,min(box[1],body[1])+ty,max(box[2],body[2])+tx,max(box[3],body[3])+ty]
margin=10.;required=max(b[2]-b[0] for b in owners.values())+2*margin;n=len(indices)
while (n*tw-width)/(n-1)<required:n+=1
assert n==4,'Unexpected bounded override extent; inspect before adding more pages'
step=(width-tw)/(n-1);viewports=[[x0+i*step,y0,tw,th] for i in range(n)];ownership={name:[i+1 for i,(x,y,w,h) in enumerate(viewports) if b[0]>=x+margin and b[2]<=x+w-margin and b[1]>=y and b[3]<=y+h] for name,b in owners.items()};assert all(ownership.values()),ownership
# Clone one existing detail, including its actual embedded image and all notes.
source_slide=prs.slides[indices[-1]];new_slide=prs.slides.add_slide(prs.slide_layouts[6])
for shape in source_slide.shapes:
 if shape.shape_type==MSO_SHAPE_TYPE.PICTURE:new_slide.shapes.add_picture(BytesIO(shape.image.blob),shape.left,shape.top,width=shape.width,height=shape.height)
 else:new_slide.shapes._spTree.insert_element_before(deepcopy(shape.element),'p:extLst')
new_slide.notes_slide.notes_text_frame.text=source_slide.notes_slide.notes_text_frame.text
lst=prs.slides._sldIdLst;entry=lst[-1];lst.remove(entry);lst.insert(indices[-1]+1,entry);new_item=deepcopy(slides[indices[-1]]);slides.insert(indices[-1]+1,new_item);group_indices=indices+[indices[-1]+1];scope_receipts=[]
for k,(index,viewport) in enumerate(zip(group_indices,viewports),1):
 item=slides[index];slide=prs.slides[index];x,y,w,h=viewport;svg.set('viewBox',f'{x} {y} {w} {h}');svg.set('width',str(w));svg.set('height',str(h));dest=base/'slide-assets'/f'sc76_clock_complete_caption_tile_{k:02}.png';cairosvg.svg2png(bytestring=ET.tostring(svg),write_to=str(dest),output_width=4560,background_color='white')
 old=next(s for s in slide.shapes if s.shape_type==MSO_SHAPE_TYPE.PICTURE);pos=(old.left,old.top,old.width,old.height);slide.shapes._spTree.remove(old._element);slide.shapes.add_picture(str(dest),pos[0],pos[1],width=pos[2],height=pos[3])
 item.update(viewport=viewport,detail_image=str(dest),detail_part=k,detail_parts=n,grid=[1,k,1,n],presentation_overlap_policy='Actual owner body+full device/master text extents; every owner contained completely in at least one tile with10-unit horizontal clearance; same1436width/fontfloor.',complete_owners=[name for name,which in ownership.items() if k in which])
 for shape in slide.shapes:
  if not shape.has_text_frame:continue
  if '— generated detail ' in shape.text:shape.text_frame.paragraphs[0].runs[0].text=f"{item['pair_id']} — clock child detail {k}/{n}"
  if shape.text.startswith('SVG viewport '):shape.text_frame.paragraphs[0].runs[0].text=f'SVG viewport x={x:.1f}, y={y:.0f}, width={w:.0f}, height={h:.0f}. Overlap retains a complete symbol and full instance/master caption in at least one tile.'
 slide.notes_slide.notes_text_frame.text+='\n\nPresentation-only overlap correction:\n'+json.dumps({'source_svg_sha256':sha(source),'viewport':viewport,'owner_full_boxes':owners,'owners_completely_contained_in_tiles':ownership,'minimum_font_px_at_1600':item['minimum_font_px_at_1600']},indent=2)
for index,(slide,item) in enumerate(zip(prs.slides,slides),1):
 old_number=item['slide'];item['slide']=index
 child=item['page_kind']=='hierarchy_child' or (item['page_kind']=='generated_detail' and item.get('hierarchy_child'))
 for shape in slide.shapes:
  if not shape.has_text_frame:continue
  for p in shape.text_frame.paragraphs:
   for run in p.runs:
    run.text=re.sub(r'\| page \d+$',f'| page {index}',run.text)
    run.text=re.sub(r'; page \d+$',f'; page {index}',run.text)
    if child:
     run.text=run.text.replace('Source formals N/A; actual inferred boundary checked','Bundle root formals N/A; child declared boundary checked').replace('Declared source interface','Child declared boundary checked; bundle root declared')
     scope_receipts.append(index)
    if item['page_kind']=='validation_appendix':run.text=run.text.replace('12 negative controls rejected','12 historical negative controls rejected')
 if item['page_kind']=='validation_appendix':
  current_path=base/'validation/open_pdk/CURRENT_SOURCE_NATIVE_CLOSURE.json';current=json.loads(current_path.read_text());slide.notes_slide.notes_text_frame.text+='\n\nLatest current positive-only native/numerical closure:\n'+json.dumps(current,indent=2)+'\nCURRENT receipt SHA256: '+sha(current_path)+'\nThe12negativecontrols are historical; the latest positive closure did not rerun or relabel that campaign.'
  item['latest_validation_current_receipt']=str(current_path);item['latest_validation_current_sha256']=sha(current_path)
prs.save(a.pptx);manifest['slides']=slides;manifest['presentation_data_repairs']={'clock_overlap_source_svg_sha256':sha(source),'clock_new_tiles':n,'new_slide_count':len(prs.slides),'child_boundary_scope_fixed':sorted(set(scope_receipts))};mp.write_text(json.dumps(manifest,indent=2)+'\n');receipt={'source_svg':str(source),'source_svg_sha256':sha(source),'source_drawio_sha256':sha(source.with_suffix('.drawio')),'source_geometry_modified':False,'old_tiles':3,'new_tiles':n,'viewports':viewports,'font_floor_preserved':slides[group_indices[0]]['minimum_font_px_at_1600'],'required_overlap':required,'actual_overlap':tw-step,'owners':owners,'complete_owner_tiles':ownership,'child_footer_pages':sorted(set(scope_receipts)),'changed_pixel_pages':sorted(set(range(124,135))|set(scope_receipts)),'meaning':'Data-only presentation change. Actual electrical/generation/source artifacts immutable.'};(base/'PRESENTATION_REPAIR_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print('updated pages',len(prs.slides),'owners',ownership,'changed',receipt['changed_pixel_pages'])
