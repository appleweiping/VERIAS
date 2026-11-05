"""One A110 derivative, only after explicit root common-source-freeze release.

--preflight reads the original and font/style metadata; it never solves a scene.
--execute needs a frozen source_hashes mapping and a fresh output directory.
"""
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from n2s.drawio import read_drawio, to_drawio, _q
from n2s.display import check_lines, scene_from_drawio, visual_diagnostics, parse_text, text_box
from n2s.realize import (_line_gap_preflight, _refine_device_text, _caption_tokens,
                         _caption_line_geometry, _caption_ink_obstacles, _caption_ink_clear)

REPO=Path('/workspace/Netlist2Schematic')
PARENT=Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked/schematic.drawio')
PARENT_SHA='4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf'
TARGETS={'dev_M8','dev_M10'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path,data):
    Path(path).write_text(json.dumps(data,indent=2,default=str)+'\n')


def source_hashes():
    files=[]
    for directory in ('src','probe','scripts'):
        files += sorted((REPO/directory).rglob('*.py'))
    files += [REPO/'tests/round7/test_line_gap_device_text.py',Path(__file__).resolve()]
    return {str(p):sha(p) for p in files if '__pycache__' not in str(p)}


def physical(sch):
    return ({iid:(i.bbox(),i.flipH,i.flipV,dict(i.sym.pins),
             {p:i.pin_xy(p) for p in i.sym.pins},i.pin_map,
             None if iid in TARGETS else i.label,
             {k:v for k,v in i.attrs.items() if iid not in TARGETS or k not in ('n2s_label_dx','n2s_label_dy')})
             for iid,i in sch.insts.items()},deepcopy(sch.wires),dict(sch.dots),
             deepcopy(sch.hports),deepcopy(sch.containers),dict(sch.header))


def raw_reflow(original_object,old_lines,new_lines):
    raw=original_object.get('label')
    if old_lines==new_lines:
        return raw
    before=_caption_tokens('\n'.join(old_lines))
    after=_caption_tokens('\n'.join(new_lines))
    raw_tokens=_caption_tokens(re.sub(r'<br\s*/?>','\n',raw,flags=re.I))
    assert before==after and raw_tokens and len(raw_tokens)==len(before)
    # The only alternate layout is one original token per line, with line1 fixed.
    assert len(new_lines)==len(after) and new_lines[0]==old_lines[0]
    return '<br>'.join(raw_tokens)


def patch_original(raw,before,after):
    original={o.get('id'):o for o in ET.fromstring(raw).iter('object')}
    computed={o.get('id'):o for o in ET.fromstring(to_drawio(after,writer='object')).iter('object')}
    result=raw
    for iid in sorted(TARGETS):
        new_label=raw_reflow(original[iid],before.insts[iid].lines(),after.insts[iid].lines())
        attrs={k:computed[iid].get(k) for k in ('n2s_label_dx','n2s_label_dy')}
        point=computed[iid].find('mxCell/mxGeometry/mxPoint[@as="offset"]')
        assert point is not None
        pattern=r'<object\b[^>]*\bid="'+re.escape(iid)+r'"[^>]*>.*?</object>'
        matches=list(re.finditer(pattern,result,re.S))
        assert len(matches)==1
        match=matches[0]
        fragment=match.group()
        cut=fragment.index('>')
        opening,rest=fragment[:cut],fragment[cut:]
        values={'label':new_label,**attrs}
        for key,value in values.items():
            if value is None:
                continue
            pat=r'(\s'+key+r'=")[^"]*(")'
            if re.search(pat,opening):
                opening=re.sub(pat,lambda m:m[1]+_q(value)+m[2],opening)
            else:
                opening+=' '+key+'="'+_q(value)+'"'
        fragment=opening+rest
        pp=r'<mxPoint\b(?=[^>]*\bas="offset")[^>]*/>'
        assert len(re.findall(pp,fragment))==1
        fragment=re.sub(pp,lambda m:ET.tostring(point,encoding='unicode'),fragment)
        result=result[:match.start()]+fragment+result[match.end():]
    return result


def masked(xml):
    root=ET.fromstring(xml)
    for o in root.iter('object'):
        if o.get('id') in TARGETS:
            o.set('label','ALLOWED_LABEL_WHITESPACE')
            for k in ('n2s_label_dx','n2s_label_dy'):
                o.attrib.pop(k,None)
            p=o.find('mxCell/mxGeometry/mxPoint[@as="offset"]')
            assert p is not None
            p.set('x','ALLOWED_OFFSET');p.set('y','ALLOWED_OFFSET')
    return ET.tostring(root)


def main():
    p=ArgumentParser()
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--preflight',action='store_true')
    modes.add_argument('--execute',action='store_true')
    p.add_argument('--freeze')
    p.add_argument('--out',required=True)
    args=p.parse_args()
    assert sha(PARENT)==PARENT_SHA
    raw=PARENT.read_text()
    before=read_drawio(raw,scene=True)
    _line_gap_preflight(before,raw)
    hashes=source_hashes()
    if args.preflight:
        dump(args.out,dict(status='read_only_preflight_no_scene_proposals',parent=str(PARENT),
            parent_sha256=PARENT_SHA,source_hashes=hashes,targets=sorted(TARGETS),
            method='unchanged legacy; then <=2 layouts x16 source-independent gap x x2 analytic interval midpoints; quantize 0.001 before unchanged G1-G6 and >=1px actual ink gate',
            max_proposals_per_caption=64,derivatives_written=0,scene_proposals=0))
        return
    assert args.freeze, 'explicit root common freeze receipt required'
    frozen=json.loads(Path(args.freeze).read_text())['source_hashes']
    assert frozen==hashes, 'production/artifact script differs from common source freeze'
    out=Path(args.out)
    out.mkdir(exist_ok=False)
    old_physical=physical(before)
    after=deepcopy(before)
    _refine_device_text(after,line_gap_fallback=True,profile='r3',caption_source_xml=raw)
    assert after.meta['text_refinement']['line_gap_fallback']['font']['raster_scales']==[1,4]
    dump(out/'REFINEMENT.json',after.meta['text_refinement'])
    checks=check_lines(scene_from_drawio(to_drawio(after,writer='object')))
    clean=all(checks.get(iid) and all(l.ok for l in checks[iid]) for iid in TARGETS)
    for iid in TARGETS:
        _,box,_,ink=_caption_line_geometry(after.insts[iid])
        clean &= _caption_ink_clear(box[0],box[1],ink,_caption_ink_obstacles(after,iid))
    assert hashes==source_hashes() and sha(PARENT)==PARENT_SHA
    if not clean:
        dump(out/'FAILURE.json',dict(status='finite_strategy_failed_no_derivative',
             parent_sha256=PARENT_SHA,source_hashes=hashes,
             final_visibility=visual_diagnostics(checks),derivatives_written=0))
        return
    assert physical(after)==old_physical
    result=patch_original(raw,before,after)
    assert masked(result)==masked(raw)
    actual=read_drawio(result,scene=True)
    assert physical(actual)==old_physical
    dialect=before.header.get('n2s_dialect','spice')
    for iid in TARGETS:
        a,b=before.insts[iid],actual.insts[iid]
        assert _caption_tokens(a.label)==_caption_tokens(b.label)
        assert parse_text(a.lines(),a.attrs['n2s_kind'],dialect)==parse_text(b.lines(),b.attrs['n2s_kind'],dialect)
    actual_checks=check_lines(scene_from_drawio(result))
    assert all(l.ok for iid in TARGETS for l in actual_checks[iid])
    for iid in TARGETS:
        _,box,_,ink=_caption_line_geometry(actual.insts[iid])
        assert _caption_ink_clear(box[0],box[1],ink,_caption_ink_obstacles(actual,iid))
    drawing=out/'schematic.drawio'
    drawing.write_text(result)
    import difflib
    (out/'XML_DIFF.patch').write_text(''.join(difflib.unified_diff(raw.splitlines(True),
        result.splitlines(True),fromfile=str(PARENT),tofile=str(drawing))))
    from n2s.align_inputs import load_prepared,registry_for
    from n2s.pipeline import evaluate
    from n2s.config import profile
    from n2s.reverify import reverify
    from verify_align_ngspice import verify_saved_drawing,required_structural_checks_passed
    metadata=json.loads(PARENT.with_name('record.json').read_text())['source_preparation']
    source=load_prepared(metadata)
    ev=evaluate(source,actual,via_drawio=False,cfg=profile('r3'))
    rv=reverify(str(drawing),source=source)
    dump(out/'EVALUATE.json',ev);dump(out/'REVERIFY.json',asdict(rv))
    assert ev['verified'] and ev['visible_full'] and rv.verified
    annotation=rv.lint.get('net_annotations',{})
    assert annotation.get('n',0)==annotation.get('checked',0)
    native=verify_saved_drawing(source,drawing,source_deck=Path(metadata['normalized_path']).read_text(),
        top=metadata.get('top') or source.name,out_dir=out/'native',registry=registry_for(metadata))
    assert required_structural_checks_passed(native)
    assert native['pin_fidelity']['devices_compared']==22
    assert native['pin_fidelity']['pins_compared']==88
    assert native['ports']['status']=='not_declared'
    assert native['ports']['actual']==['Vn','Von','Vop','Vout','Vp']
    assert native['inferred_native_boundary']['status']=='passed'
    from n2s.render import to_svg
    import cairosvg
    svg=to_svg(read_drawio(drawing.read_text(),scene=True))
    (out/'schematic.svg').write_text(svg)
    cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/'schematic_native.png'))
    cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/'schematic_enlarged.png'),scale=4)
    rendered=ET.fromstring(svg)
    group=next(e for e in rendered if e.tag.endswith('}g'))
    ox,oy=map(float,re.search(r'translate\(([^,]+),([^\)]+)\)',group.get('transform')).groups())
    cells={t.id:t for t in scene_from_drawio(drawing.read_text()).texts}
    for iid in sorted(TARGETS):
        bb=actual.insts[iid].bbox(); tb=text_box(cells[iid])
        a,b,c,d=min(bb[0],tb[0])-30,min(bb[1],tb[1])-30,max(bb[2],tb[2])+30,max(bb[3],tb[3])+30
        root=ET.fromstring(svg)
        root.set('width',str(c-a));root.set('height',str(d-b))
        root.set('viewBox',f'{a+ox} {b+oy} {c-a} {d-b}')
        background=next(e for e in root if e.tag.endswith('}rect'))
        background.set('x',str(a+ox));background.set('y',str(b+oy))
        background.set('width',str(c-a));background.set('height',str(d-b))
        region=ET.tostring(root,encoding='unicode')
        (out/(iid+'_region.svg')).write_text(region)
        for scale,suffix in ((1,'native'),(4,'enlarged')):
            cairosvg.svg2png(bytestring=region.encode(),scale=scale,
                            write_to=str(out/(iid+'_'+suffix+'.png')))
    assert hashes==source_hashes() and sha(PARENT)==PARENT_SHA
    dump(out/'SUMMARY.json',dict(status='mechanical_gates_passed_actual_pixel_review_pending',
        parent_sha256=PARENT_SHA,result_sha256=sha(drawing),source_hashes=hashes,
        derivatives_written=1,native_22_88=True,source_interface='NOT_DECLARED',
        observed_typed_boundary_count=5,visibility=visual_diagnostics(actual_checks),
        crossings=ev.get('crossings'),native=native,pixel_review='pending',
        assurance='same-family/provisional',prior_failures_and_budgets_unchanged=True))


if __name__=='__main__':
    main()
