"""Measured-master adaptation in a private native grid, preserving functional order.

No Cadence calls or public placer/router changes. Geometry is recomputed from
measured master pins/bounds, then checked independently against electrical nets.
Native execution and simulator netlisting remain separate laboratory gates.
"""
from __future__ import annotations

import copy
import heapq
import itertools
import math
from collections import defaultdict

from .virtuoso import MappingError, ORIENTS


def _xy(p):
    if not isinstance(p, (list, tuple)) or len(p) != 2 or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in p):
        raise MappingError(f"Invalid measured point: {p!r}")
    return tuple(float(v) for v in p)


def _box(raw):
    if not isinstance(raw, (list, tuple)) or len(raw) != 4:
        raise MappingError("Measured bbox must be [xmin, ymin, xmax, ymax]")
    x0, y0 = _xy(raw[:2]); x1, y1 = _xy(raw[2:])
    if x0 >= x1 or y0 >= y1:
        raise MappingError("Measured bbox has no positive area")
    return x0, y0, x1, y1


def _transform(p, orient):
    a, b, c, d = ORIENTS[orient]
    return a*p[0]+b*p[1], c*p[0]+d*p[1]


def _rect(box, origin, orient):
    ps = [_transform(p, orient) for p in itertools.product((box[0], box[2]), (box[1], box[3]))]
    return [origin[0]+min(p[0] for p in ps), origin[1]+min(p[1] for p in ps),
            origin[0]+max(p[0] for p in ps), origin[1]+max(p[1] for p in ps)]


def _grid(p, grid, *, exact=False):
    q = tuple(round(v/grid) for v in _xy(p))
    if exact and any(abs(qv*grid-v) > grid*1e-6 for qv, v in zip(q, p)):
        raise MappingError("Measured master pin is off snap_grid; choose the actual finer native grid")
    return q


def _line(a, b):
    if a[0] != b[0] and a[1] != b[1]:
        raise MappingError("Non-Manhattan native wire")
    dx = (b[0] > a[0]) - (b[0] < a[0]); dy = (b[1] > a[1]) - (b[1] < a[1])
    return [(a[0]+i*dx, a[1]+i*dy) for i in range(abs(a[0]-b[0])+abs(a[1]-b[1])+1)]


def _compress(path):
    out = []
    for p in path:
        if out and p == out[-1]:
            continue
        while len(out) > 1 and ((out[-2][0] == out[-1][0] == p[0]) or (out[-2][1] == out[-1][1] == p[1])):
            out.pop()
        out.append(p)
    return out


def _inside(p, box):
    return box[0] < p[0] < box[2] and box[1] < p[1] < box[3]


def _overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _specs(design, mapping, grid):
    symbols = {}
    for key, cell in design['cells'].items():
        pins = {p['name']: [0, -i*4*grid] for i, p in enumerate(cell['ports'])}
        symbols[key] = dict(pins=pins, bbox=[-grid, -max(0, len(pins)-1)*4*grid-grid, 5*grid, grid])
    specs = {}
    for key, cell in design['cells'].items():
        for dev in cell['devices']:
            if dev.get('child_cell'):
                child = dev['child_cell']; ports = design['cells'][child]['ports']
                roles = list(dev['pins'])
                declared = [p['name'] for p in ports]
                if roles != declared and roles != [f'p{i}' for i in range(len(ports))]:
                    raise MappingError("Parent ordered pin roles differ from child declared interface")
                spec = dict(pins={r: dict(terminal=p['name'], xy=symbols[child]['pins'][p['name']])
                                  for r, p in zip(roles, ports)}, bbox=symbols[child]['bbox'])
            else:
                spec = mapping.get('masters', {}).get(f"{dev['kind']}:{dev['model']}")
                if not spec or not spec.get('confirmed') or spec.get('model_by_master') != dev['model']:
                    raise MappingError(f"Unconfirmed master/model for {dev['name']}")
            box = _box(spec.get('bbox'))
            if set(spec.get('pins', {})) != set(dev['pins']):
                raise MappingError(f"Incomplete measured pin roles for {dev['name']}")
            terminals = []
            for role, pin in spec['pins'].items():
                p = _xy(pin.get('xy'))
                if not pin.get('terminal') or not (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]):
                    raise MappingError(f"Measured pin {dev['name']}.{role} is outside its master bbox")
                _grid(p, grid, exact=True)
                terminals.append(pin['terminal'])
            if len(set(terminals)) != len(terminals):
                raise MappingError("Two roles map to the same measured terminal")
            specs[key, dev['name']] = dict(pins=spec['pins'], bbox=box)
    return specs, symbols


def _pose(dev, spec, scale, grid, expansion):
    targets = {r: [p[0]*scale*expansion, -p[1]*scale*expansion] for r, p in dev['pin_positions'].items()}
    options = []
    for index, orient in enumerate(ORIENTS):
        pins = {r: _transform(_xy(p['xy']), orient) for r, p in spec['pins'].items()}
        origin = tuple(round(sum(targets[r][j]-pins[r][j] for r in pins)/len(pins)/grid)*grid for j in (0, 1))
        error = sum((origin[j]+p[j]-targets[r][j])**2 for r, p in pins.items() for j in (0, 1))
        options.append((error, index, origin, orient, pins))
    _, _, origin, orient, localpins = min(options)
    positions = {r: [origin[j]+p[j] for j in (0, 1)] for r, p in localpins.items()}
    return dict(origin=list(origin), orientation=orient, bbox=_rect(spec['bbox'], origin, orient), pins=positions)


def _astar(start, goals, blocked, occupied, net, bounds, limit=150000):
    goalset = set(goals)
    if start in goalset:
        return [start]
    def h(p):
        return min(abs(p[0]-q[0])+abs(p[1]-q[1]) for q in goalset)
    heap, cost, parent = [(h(start), 0, start)], {start: 0}, {}
    while heap and len(cost) <= limit:
        _, g, p = heapq.heappop(heap)
        if g != cost[p]:
            continue
        if p in goalset:
            path = [p]
            while p != start:
                p = parent[p]; path.append(p)
            return path[::-1]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (p[0]+dx, p[1]+dy)
            if not (bounds[0] <= q[0] <= bounds[2] and bounds[1] <= q[1] <= bounds[3]):
                continue
            if q in blocked or occupied.get(q, net) != net:
                continue
            if g+1 < cost.get(q, math.inf):
                cost[q], parent[q] = g+1, p
                heapq.heappush(heap, (g+1+h(q), g+1, q))
    return None


def _route_cell(cell, specs, scale, grid, expansion, allow_labels, route_order='small_first'):
    result = copy.deepcopy(cell)
    poses = {d['name']: _pose(d, specs[d['name']], scale, grid, expansion) for d in cell['devices']}
    # The native adapter may expand rows/columns but may not reorder functional
    # stages. Pin-centroid order is independent of the measured master origin.
    for a, b in itertools.combinations(cell['devices'], 2):
        for axis in (0, 1):
            original = sum(p[axis] for p in b['pin_positions'].values())/len(b['pins']) - sum(
                p[axis] for p in a['pin_positions'].values())/len(a['pins'])
            placed = sum(p[axis] for p in poses[b['name']]['pins'].values())/len(b['pins']) - sum(
                p[axis] for p in poses[a['name']]['pins'].values())/len(a['pins'])
            if axis == 1: placed = -placed
            if abs(original*scale) >= grid and original*placed <= 0:
                raise MappingError("Measured geometry would reverse functional device order")
    boxes = {n: [v/grid for v in p['bbox']] for n, p in poses.items()}
    if any(_overlap(a, b) for a, b in itertools.combinations(boxes.values(), 2)):
        raise MappingError("Measured masters overlap at this spacing")
    blocked = set()
    for box in boxes.values():
        blocked.update((x, y) for x in range(math.floor(box[0])+1, math.ceil(box[2]))
                       for y in range(math.floor(box[1])+1, math.ceil(box[3])))
    pins = {}
    for d in cell['devices']:
        for role, p in poses[d['name']]['pins'].items():
            q = _grid(p, grid, exact=True)
            if q in pins and pins[q] != d['pins'][role]:
                raise MappingError("Measured pins of different nets coincide")
            pins[q] = d['pins'][role]
    occupied = dict(pins); targets = defaultdict(list); wires = []; fallback = []
    def add_wire(net, path):
        for p in path:
            if occupied.get(p, net) != net:
                raise MappingError("Native route would short different nets")
            occupied[p] = net
        path = _compress(path)
        if len(path) >= 2:
            wires.append(dict(net=net, points=[[x*grid/scale, -y*grid/scale] for x, y in path]))
    for dev in result['devices']:
        pose = poses[dev['name']]; box = boxes[dev['name']]
        dev['native_placement'] = pose
        dev['pin_positions'] = {r: [p[0]/scale, -p[1]/scale] for r, p in pose['pins'].items()}
        for role, p in pose['pins'].items():
            start = _grid(p, grid, exact=True); net = dev['pins'][role]
            candidates = [(math.floor(box[0])-1, start[1]), (math.ceil(box[2])+1, start[1]),
                          (start[0], math.floor(box[1])-1), (start[0], math.ceil(box[3])+1)]
            paths = sorted((_line(start, end) for end in candidates), key=lambda p: (len(p), p[-1]))
            path = next((p for p in paths if all(occupied.get(q, net) == net and not any(
                _inside(q, other) for name, other in boxes.items() if name != dev['name']) for q in p)), None)
            if path is None:
                raise MappingError(f"No safe measured pin escape for {dev['name']}.{role}")
            add_wire(net, path); targets[net].append(path[-1])
    def anchor(raw, net):
        desired = _grid((raw[0]*scale*expansion, -raw[1]*scale*expansion), grid)
        for radius in range(50):
            for dx in range(-radius, radius+1):
                for dy in sorted({radius-abs(dx), -(radius-abs(dx))}):
                    p = (desired[0]+dx, desired[1]+dy)
                    if p not in blocked and occupied.get(p, net) == net:
                        occupied[p] = net; targets[net].append(p)
                        return [p[0]*grid/scale, -p[1]*grid/scale]
        raise MappingError("No safe native port/label anchor")
    for port in result['ports']:
        port['point'] = anchor(port['point'], port['name'])
    # The compiler names every actual native wire. Old draw.io label anchors
    # are annotations, not additional electrical terminals that need routing.
    # Retaining their arbitrary old locations can force needless closed loops.
    # Original label locations remain in the unmodified source design.json.
    result['labels'] = []
    allpoints = list(occupied) or [(0, 0)]
    bounds = (min(p[0] for p in allpoints)-30, min(p[1] for p in allpoints)-30,
              max(p[0] for p in allpoints)+30, max(p[1] for p in allpoints)+30)
    order = sorted(targets.items(), key=lambda kv: (len(kv[1]), kv[0]), reverse=route_order == 'large_first')
    for net, points in order:
        tree = {points[0]}
        for point in dict.fromkeys(points[1:]):
            path = _astar(point, tree, blocked, occupied, net, bounds)
            if path is None:
                if not allow_labels:
                    raise MappingError(f"Native geometry routing cannot connect {net}; explicit label fallback is disabled")
                fallback.append(net)
                # Each pin already has a real, labelled native wire stub.
                # Port/label-only endpoints still need their own wire stub.
                path = next(([point, q] for q in ((point[0]+1, point[1]), (point[0]-1, point[1]),
                                                  (point[0], point[1]+1), (point[0], point[1]-1))
                             if q not in blocked and occupied.get(q, net) == net), None)
                if path is None:
                    raise MappingError("Cannot create a safe explicit native label stub")
            add_wire(net, path); tree.update(path)
    result['wires'] = wires
    # Port and label anchors are native coordinates after inverse storage conversion.
    result['native_adaptation'] = dict(expansion=expansion, route_order=route_order, label_fallback_nets=sorted(set(fallback)))
    return result


def audit_geometry(design, mapping):
    """Check emitted geometry, pin fits, named wire contact and accidental shorts.

    Wire names are visible native labels emitted by the compiler. Same-name
    disconnected stubs are therefore legitimate only as explicit labelled nets.
    This is an offline construction check, never a native execution certificate.
    """
    scale, grid = mapping['coordinate_scale'], mapping['snap_grid']
    specs, _ = _specs(design, mapping, grid)
    errors = []; count = 0
    for key, cell in design['cells'].items():
        contacts = defaultdict(set)
        adjacent = defaultdict(set)
        anchors = defaultdict(list)
        def point(p): return _grid((p[0]*scale, -p[1]*scale), grid, exact=True)
        for wire in cell['wires']:
            if not wire.get('net') or len(wire['points']) < 2:
                errors.append(f'{key}: unnamed/degenerate wire'); continue
            for a, b in zip(wire['points'], wire['points'][1:]):
                segment = _line(point(a), point(b))
                for p in segment:
                    contacts[p].add(wire['net'])
                for p, q in zip(segment, segment[1:]):
                    adjacent[p].add(q); adjacent[q].add(p)
        for label in cell['labels']:
            contacts[point(label['point'])].add(label['net'])
        for port in cell['ports']:
            contacts[point(port['point'])].add(port['name'])
            anchors[port['name']].append(point(port['point']))
        boxes = []
        for dev in cell['devices']:
            pose = dev.get('native_placement')
            if not pose:
                errors.append(f'{key}/{dev["name"]}: missing measured placement'); continue
            boxes.append(_rect(specs[key, dev['name']]['bbox'], pose['origin'], pose['orientation']))
            for role, net in dev['pins'].items():
                count += 1
                q = _transform(specs[key, dev['name']]['pins'][role]['xy'], pose['orientation'])
                measured = [q[j]+pose['origin'][j] for j in (0, 1)]
                if point(dev['pin_positions'][role]) != _grid(measured, grid, exact=True):
                    errors.append(f'{key}/{dev["name"]}.{role}: master pin fit mismatch')
                touched = contacts[point(dev['pin_positions'][role])]
                anchors[net].append(point(dev['pin_positions'][role]))
                if touched != {net}:
                    errors.append(f'{key}/{dev["name"]}.{role}: expected {net}, actual visible nets {sorted(touched)}')
        for p, nets in contacts.items():
            if len(nets) > 1:
                errors.append(f'{key}: short at {p}: {sorted(nets)}')
        if any(_overlap(a, b) for a, b in itertools.combinations(boxes, 2)):
            errors.append(f'{key}: measured master bodies overlap')
        fallback = set(cell.get('native_adaptation', {}).get('label_fallback_nets', []))
        if fallback and not mapping.get('allow_label_fallback', False):
            errors.append(f'{key}: label fallback was not authorized in mapping')
        for net, points in anchors.items():
            reached, stack = set(), [points[0]]
            while stack:
                p = stack.pop()
                if p in reached: continue
                reached.add(p)
                stack.extend(q for q in adjacent[p] if contacts[q] == {net} and q not in reached)
            if not set(points) <= reached and net not in fallback:
                errors.append(f'{key}: {net} has disconnected anchors without explicit label fallback')
    return dict(offline_geometry_verified=not errors, pins_checked=count, errors=errors,
                native_execution='not_run', native_netlist_verified=False)


def adapt_design(design, mapping):
    """Use measured sizes/pins; retry spacing without changing functional order."""
    scale, grid = mapping.get('coordinate_scale'), mapping.get('snap_grid')
    if not isinstance(scale, (int, float)) or not math.isfinite(scale) or not scale > 0 or not isinstance(grid, (int, float)) or not math.isfinite(grid) or not grid > 0:
        raise MappingError("Positive coordinate_scale and snap_grid are required for native adaptation")
    specs, symbols = _specs(design, mapping, grid)
    result = copy.deepcopy(design); reports = {}
    for key, cell in design['cells'].items():
        failures = []
        for expansion, route_order in itertools.product((1, 1.5, 2, 3, 4), ('small_first', 'large_first')):
            try:
                result['cells'][key] = _route_cell(cell, {d['name']: specs[key, d['name']] for d in cell['devices']},
                                                  scale, grid, expansion, mapping.get('allow_label_fallback', False), route_order)
                break
            except MappingError as exc:
                failures.append(str(exc))
        else:
            raise MappingError(f"Measured-master adaptation failed for {key}: {failures[-1]}")
        reports[key] = dict(result['cells'][key]['native_adaptation'], previous_attempts=failures,
                            instances=len(cell['devices']))
    result['native_symbols'] = symbols
    audit = audit_geometry(result, mapping)
    if not audit['offline_geometry_verified']:
        raise MappingError('Adapted native geometry failed: ' + '; '.join(audit['errors'][:5]))
    result['native_geometry'] = dict(policy='measured_local', cells=reports, audit=audit)
    return result, result['native_geometry']
