from pathlib import Path
from dataclasses import asdict, replace
from copy import deepcopy
import difflib
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from n2s.align_inputs import load_prepared, registry_for
from n2s.config import profile
from n2s.display import check_lines, scene_from_drawio, text_box, visual_diagnostics
from n2s.drawio import read_drawio, to_drawio
from n2s.pipeline import evaluate
from n2s.realize import _refine_device_text
from n2s.render import to_svg
from n2s.reverify import reverify
from verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed
import cairosvg

OUT = Path(__file__).resolve().parent
PARENT = Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked/schematic.drawio')
REPO = Path('/workspace/Netlist2Schematic')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, default=str) + '\n')


def physical(sch):
    return ({iid: (i.bbox(), i.flipH, i.flipV, dict(i.sym.pins),
                   {p: i.pin_xy(p) for p in i.sym.pins}, i.pin_map, i.label,
                   {k: v for k, v in i.attrs.items() if k not in ('n2s_label_dx', 'n2s_label_dy')})
             for iid, i in sch.insts.items()}, deepcopy(sch.wires), dict(sch.dots),
            deepcopy(sch.hports), deepcopy(sch.containers))


raw = PARENT.read_bytes()
assert sha(raw) == '4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf'
original_xml = raw.decode()
saved = read_drawio(original_xml, scene=True)
before_physical = physical(saved)
before_scene = scene_from_drawio(original_xml)
before_checks = check_lines(before_scene)
source_hashes = {str(REPO / p): sha((REPO / p).read_bytes()) for p in (
    'src/n2s/realize.py', 'src/n2s/intent.py', 'scripts/run_align_review.py',
    'scripts/r4_run_designer.py', 'tests/round7/test_obstacle_edge_device_text.py')}
_refine_device_text(saved, edge_fallback=True, profile='r3')
assert physical(saved) == before_physical
refinement = saved.meta['text_refinement']
accepted = [r for r in refinement['obstacle_edge_fallback']['cells'] if r['accepted']]
assert {r['cell'] for r in accepted} == {'dev_M8', 'dev_M10'}
writer_xml = to_drawio(saved, writer='object')
writer_root = ET.fromstring(writer_xml)
computed = {o.get('id'): o for o in writer_root.iter('object')}
result_xml = original_xml
changes = []
for record in accepted:
    iid = record['cell']
    obj = computed[iid]
    attrs = {k: obj.get(k) for k in ('n2s_label_dx', 'n2s_label_dy')}
    point = obj.find('mxCell/mxGeometry/mxPoint[@as="offset"]')
    assert point is not None and all(v is not None for v in attrs.values())
    found = list(re.finditer(r'<object\b[^>]*\bid="' + re.escape(iid) + r'"[^>]*>.*?</object>', result_xml, re.S))
    assert len(found) == 1
    match = found[0]
    fragment = match.group()
    opening_end = fragment.index('>')
    opening, rest = fragment[:opening_end], fragment[opening_end:]
    for key, value in attrs.items():
        attr_pattern = r'(\s' + key + r'=")[^"]*(")'
        if re.search(attr_pattern, opening):
            opening = re.sub(attr_pattern, lambda m: m[1] + value + m[2], opening)
        else:
            opening += ' ' + key + '="' + value + '"'
    new_fragment = opening + rest
    point_pattern = r'<mxPoint\b(?=[^>]*\bas="offset")[^>]*/>'
    assert len(re.findall(point_pattern, new_fragment)) == 1
    new_fragment = re.sub(point_pattern, lambda _: ET.tostring(point, encoding='unicode'), new_fragment)
    result_xml = result_xml[:match.start()] + new_fragment + result_xml[match.end():]
    changes.append({'cell': iid, 'attrs': attrs, 'writer_offset': dict(point.attrib)})


def mask_offsets(xml):
    root = ET.fromstring(xml)
    for obj in root.iter('object'):
        if obj.get('id') not in {r['cell'] for r in accepted}:
            continue
        for key in ('n2s_label_dx', 'n2s_label_dy'):
            obj.attrib.pop(key, None)
        point = obj.find('mxCell/mxGeometry/mxPoint[@as="offset"]')
        point.set('x', 'MASKED')
        point.set('y', 'MASKED')
    return ET.tostring(root, encoding='unicode')


assert mask_offsets(original_xml) == mask_offsets(result_xml)
after_scene = scene_from_drawio(result_xml)
assert before_scene.bodies == after_scene.bodies
assert before_scene.wires == after_scene.wires
assert before_scene.page_bounds == after_scene.page_bounds
assert before_scene.background == after_scene.background
before_texts = {t.id: t for t in before_scene.texts}
after_texts = {t.id: t for t in after_scene.texts}
writer_texts = {t.id: t for t in scene_from_drawio(writer_xml).texts}
assert before_texts.keys() == after_texts.keys()
for iid, text in after_texts.items():
    if iid in {r['cell'] for r in accepted}:
        assert replace(before_texts[iid], offset=text.offset) == text
        assert text.offset == writer_texts[iid].offset
        assert text_box(text) == text_box(writer_texts[iid])
    else:
        assert before_texts[iid] == text
after_checks = check_lines(after_scene)
assert all(line.ok for lines in after_checks.values() for line in lines)
actual = read_drawio(result_xml, scene=True)
assert physical(actual) == before_physical
drawing = OUT / 'schematic.drawio'
drawing.write_text(result_xml)
(OUT / 'XML_DIFF.patch').write_text(''.join(difflib.unified_diff(
    original_xml.splitlines(True), result_xml.splitlines(True), fromfile=str(PARENT), tofile=str(drawing))))
dump(OUT / 'REFINEMENT.json', refinement)
record = json.loads(PARENT.with_name('record.json').read_text())
metadata = record['source_preparation']
source = load_prepared(metadata)
ev = evaluate(source, actual, via_drawio=False, cfg=profile('r3'))
rv = reverify(str(drawing), source=source)
dump(OUT / 'EVALUATE.json', ev)
dump(OUT / 'REVERIFY.json', asdict(rv))
assert ev['verified'] and ev['visible_full'] and rv.verified
assert rv.lint.get('net_annotations', {}).get('n', 0) == rv.lint.get('net_annotations', {}).get('checked', 0)
native = verify_saved_drawing(source, drawing,
    source_deck=Path(metadata['normalized_path']).read_text(), top=metadata.get('top') or source.name,
    out_dir=OUT / 'native', registry=registry_for(metadata))
assert required_structural_checks_passed(native)
assert native['pin_fidelity']['devices_compared'] == 22
assert native['pin_fidelity']['pins_compared'] == 88
assert native['ports']['status'] == 'not_declared'
assert native['inferred_native_boundary']['status'] == 'passed'
assert native['ports']['actual'] == ['Vn', 'Von', 'Vop', 'Vout', 'Vp']
svg = to_svg(read_drawio(drawing.read_text(), scene=True))
(OUT / 'schematic.svg').write_text(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(OUT / 'schematic_native.png'))
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(OUT / 'schematic_review.png'), output_width=2200)
svg_root = ET.fromstring(svg)
g = next(c for c in svg_root if c.tag.endswith('}g'))
ox, oy = map(float, re.search(r'translate\(([^,]+),([^\)]+)\)', g.get('transform')).groups())
regions = []
for item in accepted:
    iid = item['cell']
    body, box = after_scene.bodies[iid], text_box(after_texts[iid])
    dot = after_scene.bodies[item['blocker']]
    region = (min(body[0], box[0], dot[0])-20, min(body[1], box[1], dot[1])-20,
              max(body[2], box[2], dot[2])+20, max(body[3], box[3], dot[3])+20)
    root = ET.fromstring(svg)
    width, height = region[2]-region[0], region[3]-region[1]
    root.set('width', str(width)); root.set('height', str(height))
    root.set('viewBox', f'{region[0]+ox} {region[1]+oy} {width} {height}')
    background = next(c for c in root if c.tag.endswith('}rect'))
    background.set('x', str(region[0]+ox)); background.set('y', str(region[1]+oy))
    background.set('width', str(width)); background.set('height', str(height))
    view = ET.tostring(root, encoding='unicode')
    (OUT / f'{iid}_region.svg').write_text(view)
    for scale, suffix in ((1, 'native'), (4, 'enlarged')):
        cairosvg.svg2png(bytestring=view.encode(), write_to=str(OUT / f'{iid}_{suffix}.png'), scale=scale,
                        background_color='white')
    regions.append({'cell': iid, 'world_bbox': region})
assert PARENT.read_bytes() == raw
assert source_hashes == {p: sha(Path(p).read_bytes()) for p in source_hashes}
summary = {'status': 'mechanical_checks_passed_pixel_review_pending',
    'scope': 'One text-only derivative of exact prior presentation; no routing, layout search, reselection, mirror, glyph redraw or candidate-score change.',
    'parent': str(PARENT), 'parent_sha256': sha(raw), 'result': str(drawing),
    'result_sha256': sha(drawing.read_bytes()), 'source_hashes': source_hashes,
    'selected_lineage': record['generation']['selected_artifact'],
    'original_search_budget_unchanged': record['generation']['requested_budget'],
    'historical_candidate_scores_unchanged': True, 'only_xml_offset_fields_changed': True,
    'full_physical_and_nonoffset_attrs_unchanged': True, 'all_unknown_context_preserved': True,
    'actual_result_scene_matches_checked_target_offsets_and_boxes': True,
    'changes': changes, 'before_visibility': visual_diagnostics(before_checks),
    'after_visibility': visual_diagnostics(after_checks),
    'saved_structure_verified': ev['verified'], 'visible_full': ev['visible_full'],
    'reverified': rv.verified, 'annotation_lint': rv.lint.get('net_annotations'),
    'native_required_passed': required_structural_checks_passed(native),
    'native': {k: native[k] for k in ('native', 'structure', 'name_bound', 'pin_fidelity', 'ports', 'inferred_native_boundary', 'simulation')},
    'final_metrics': {k: ev.get(k) for k in ('crossings', 'symbol_overlaps', 'wire_through_symbol', 'visual_severe', 'visual_warnings')},
    'regions': regions, 'pixel_review': 'pending', 'assurance': 'same-family/provisional'}
dump(OUT / 'SUMMARY.json', summary)
print(json.dumps({k: summary[k] for k in ('status', 'parent_sha256', 'result_sha256', 'after_visibility', 'native_required_passed', 'final_metrics')}))
