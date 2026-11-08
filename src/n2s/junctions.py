"""Audit real branch points and add sparse, wired node names for presentation.

Never infer a connection from matching wire metadata or from a bare crossing.
This is a post-selection display operation; frozen search metrics stay unchanged.
The caller must verify both the input and the actual saved output against its source.
"""
from __future__ import annotations

import copy
import math

from .extract import _near, _on_segment
from .metrics import _segments, _seg_hits_box
from .realize import _label_box, _netlabel_symbol
from .schematic import Inst, NAME_ROLES


def junction_report(sch):
    """Find wire/pin branch points, excluding unmarked interior/interior crossings."""
    segs = _segments(sch)
    points = {tuple(p) for w in sch.wires for p in (w.pts[0], w.pts[-1])}
    pins = [i.pin_xy(r) for i in sch.insts.values() if i.role == 'device' for r in i.sym.pins]
    # All real symbol pins and hierarchical ports connect intersecting wires in
    # extraction. A naming/rail pin at an interior crossing is not a bare cross.
    points.update(i.pin_xy(r) for i in sch.insts.values() for r in i.sym.pins)
    points.update((h.x, h.y) for h in sch.hports.values())
    points.update((x, y) for x, y, _ in sch.dots.values())
    branches = []
    for p in sorted(points):
        arms, nets = set(), set()
        for _, net, a, b in segs:
            if not _on_segment(p, a, b):
                continue
            if net:
                nets.add(net)
            for q in (a, b):
                dx, dy = q[0] - p[0], q[1] - p[1]
                length = math.hypot(dx, dy)
                if length > 1:
                    arms.add((round(dx / length, 6), round(dy / length, 6)))
        degree = len(arms) + sum(_near(p, q) for q in pins)
        if len(arms) >= 2 and degree >= 3:
            marked = any(_near(p, (x, y)) for x, y, _ in sch.dots.values())
            branches.append({'point': list(p), 'degree': degree, 'nets': sorted(nets), 'marked': marked})
    conflicts = [b for b in branches if len(b['nets']) > 1]
    missing = [b for b in branches if not b['marked'] and len(b['nets']) <= 1]
    return {'branches': branches, 'missing': missing, 'conflicting_contacts': conflicts,
            'n_branches': len(branches), 'n_dots': len(sch.dots),
            'all_branches_marked': not missing and not conflicts}


def _text_box(inst):
    if inst.role == 'netlabel':
        from .display import CHAR_W, LINE_H
        x, y = inst.pin_xy('t')
        width, height = CHAR_W * 11 * len(inst.label), LINE_H * 11
        return (x - width - 3, y if inst.flipV else y - height,
                x - 3, y + height if inst.flipV else y) if inst.flipH else (
                x + 3, y if inst.flipV else y - height,
                x + 3 + width, y + height if inst.flipV else y)
    return inst.bbox() if inst.is_text else _label_box(inst)


def _overlap(a, b, gap=2):
    return min(a[2], b[2]) + gap > max(a[0], b[0]) and min(a[3], b[3]) + gap > max(a[1], b[1])


def annotate_junctions(c, sch, *, names=True):
    """Copy a verified drawing, mark missing branches, name unnamed >=3-pin nodes.

    Existing named rails/ports/nets are not repeated. Names attach to existing
    branch points, one per net; no wires are removed, added, or rerouted. A crowded
    node is reported instead of forcing overlapping text. Multi-page hierarchies
    must be processed per cell against that cell's circuit.
    """
    out = copy.deepcopy(sch)
    before = junction_report(out)
    added_dots = []
    for branch in before['missing']:
        # An endpoint or device pin already joins these wires in extraction.
        # Conflicting route identities are unsafe to annotate automatically.
        if len(branch['nets']) > 1:
            continue
        idx = len(out.dots) + 1
        while f'jmark{idx}' in out.dots:
            idx += 1
        x, y = branch['point']
        out.dots[f'jmark{idx}'] = (x, y, next(iter(branch['nets']), None))
        added_dots.append(branch['point'])
    named = {(i.net or i.label).casefold() for i in out.insts.values()
             if i.role in NAME_ROLES and (i.net or i.label)}
    degree = c.net_degree()
    candidates = {}
    for branch in junction_report(out)['branches']:
        if branch['marked'] and len(branch['nets']) == 1:
            net = branch['nets'][0]
            if net in degree and degree[net] >= 3 and net.casefold() not in named:
                candidates.setdefault(net, []).append(branch['point'])
    added, skipped = [], []
    if names:
        segs = _segments(out)
        boxes = [i.bbox() for i in out.insts.values() if i.role != 'netlabel']
        dot_boxes = [(x - 3, y - 3, x + 3, y + 3) for x, y, _ in out.dots.values()]
        boxes += [box for i in out.insts.values() if (box := _text_box(i))]
        for net in sorted(candidates, key=lambda n: (-degree[n], n)):
            sym = _netlabel_symbol(net)
            placed = False
            for x, y in sorted(candidates[net]):
                for fh, fv in ((False, False), (True, False), (False, True), (True, True)):
                    idx = len(out.insts) + 1
                    while f'jname{idx}' in out.insts:
                        idx += 1
                    inst = Inst(f'jname{idx}', sym, x - (sym.w if fh else 0), y - (0 if fv else sym.h),
                                flipH=fh, flipV=fv, label=net, role='netlabel', net=net,
                                attrs={'n2s_presentation': 'wired_junction_name'})
                    box = _text_box(inst)
                    inset = (box[0]+1, box[1]+1, box[2]-1, box[3]-1)
                    if (any(_overlap(box, b) for b in boxes)
                            or any(_overlap(inset, b, gap=0) for b in dot_boxes)
                            or any(_seg_hits_box(a, b, inset) for _, _, a, b in segs)):
                        continue
                    out.add(inst)
                    out.netlabels.append(inst.id)
                    boxes.append(box)
                    added.append({'net': net, 'point': [x, y], 'cell': inst.id})
                    placed = True
                    break
                if placed:
                    break
            if not placed:
                skipped.append({'net': net, 'reason': 'no_clear_text_quadrant_at_existing_junction'})
    return out, {'before': before, 'after': junction_report(out), 'added_dots': added_dots,
                 'added_names': added, 'skipped_names': skipped,
                 'policy': 'one existing-name label per unnamed source node with >=3 pins; wires unchanged'}


def write_presentation(c, sch, output, *, straighten=True, names=True, check=None):
    """Production display sidecar, independently checked from its saved bytes.

    Search scores and the selected raw file are not rewritten by this operation.
    Cleanup and node naming have separate reports and actual final measurements.
    Node naming (names=True): >=3-pin nodes get a wired name label at an existing branch point (annotate_junctions);
    every other internal node still unnamed gets a node-name text beside its wire (n2s.net_annotations, round 4),
    checked on the saved bytes by reverify (NetAnnotation* errors make presentation_ok False).
    """
    import hashlib
    import json
    from pathlib import Path
    from .config import profile
    from .drawio import read_drawio, to_drawio
    from .pipeline import evaluate
    from .render import to_svg

    cfg = profile('r3')
    # check: the caller's own equivalence gate (round 6: designs with black boxes, which the r3 certificate does not
    # model, use the engine's 'bbstrict' check before and after the presentation edits)
    before = evaluate(c, sch, cfg=cfg) if check is None else {'verified': bool(check(sch)), 'visible_full': None}
    if not before['verified']:
        raise ValueError('Source drawing is unverified; presentation cannot repair its circuit contract')
    if straighten:
        from .wire_cleanup import cleanup_common_source_buses
        routed, cleanup = cleanup_common_source_buses(c, sch)
    else:
        routed, cleanup = sch, {'status': 'disabled'}
    out, annotation = annotate_junctions(c, routed, names=names)
    node_names, node_check = {'status': 'disabled'}, None
    if names:   # round 4: every internal node still unnamed gets its name as a node-name text (n2s.net_annotations)
        from .net_annotations import annotate_net_names
        node_names = annotate_net_names(out)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_drawio(out, cfg=cfg), encoding='utf-8')
    saved = read_drawio(path.read_text(encoding='utf-8'), scene=True)
    after = evaluate(c, saved, via_drawio=False, cfg=cfg) if check is None else \
        {'verified': bool(check(saved)), 'visible_full': None}
    audit = junction_report(saved)
    if names and node_names.get('placed'):
        from .reverify import reverify
        rv = reverify(str(path), source=c)
        node_check = {'lint': rv.lint.get('net_annotations'),
                      'errors': [[i.code, i.detail] for i in rv.issues if i.code.startswith('NetAnnotation')]}
    ok = (after['verified'] and audit['all_branches_marked']
          and not (before['visible_full'] is True and after['visible_full'] is not True)
          and not (node_check and node_check['errors']))
    report = {'presentation_ok': bool(ok), 'before': before, 'after': after,
              'cleanup': cleanup, 'annotation': annotation, 'saved_junction_audit': audit,
              'node_names': node_names, 'node_name_check': node_check,
              'output_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'metrics_population': 'separate display copy; never replaces frozen search scores'}
    path.with_suffix('.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    path.with_suffix('.svg').write_text(to_svg(saved), encoding='utf-8')
    return report
