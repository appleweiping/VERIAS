"""Independent LT source contact audit based on a point/edge graph and flood fill.

No union-find or N2S parsing/extraction is shared with the producer or curator.
Coordinates are private source-audit evidence and never a generator interface.
"""
from collections import defaultdict
import hashlib
import re


def asy(data):
    text = data.decode() if isinstance(data, bytes) else data
    pins, attributes = [], {}
    for line in text.splitlines():
        parts = line.split(maxsplit=2)
        if not parts: continue
        if parts[0] == "SYMATTR":
            attributes[parts[1]] = parts[2]
        elif parts[0] == "PIN":
            xy = line.split()[1:3]
            pins.append({"xy": tuple(map(int, xy))})
        elif parts[0] == "PINATTR":
            if not pins: raise ValueError("PINATTR before PIN")
            pins[-1][parts[1]] = parts[2]
    pins.sort(key=lambda p: int(p["SpiceOrder"]))
    if [int(p["SpiceOrder"]) for p in pins] != list(range(1, len(pins) + 1)):
        raise ValueError("nonunique/incomplete official pin order")
    return {"pins": pins, "attributes": attributes}


def on_segment(point, segment):
    (x, y), ((ax, ay), (bx, by)) = point, segment
    return (bx - ax) * (y - ay) == (by - ay) * (x - ax) and min(ax, bx) <= x <= max(ax, bx) and min(ay, by) <= y <= max(ay, by)


def contact_graph(data, libraries):
    text = data.decode() if isinstance(data, bytes) else data
    wires, flags, components, source_text, lines = [], [], [], [], []
    for line_number, raw in enumerate(text.splitlines(), 1):
        ts = raw.split()
        if not ts:
            lines.append({"line": line_number, "kind": "blank", "raw": raw}); continue
        command = ts[0]
        if command not in {"Version", "SHEET", "WIRE", "FLAG", "SYMBOL", "WINDOW", "SYMATTR", "TEXT", "RECTANGLE"}:
            raise ValueError("unclassified ASC command " + command)
        lines.append({"line": line_number, "kind": command, "raw": raw})
        if command == "WIRE":
            a, b = tuple(map(int, ts[1:3])), tuple(map(int, ts[3:5]))
            if a == b or (a[0] != b[0] and a[1] != b[1]): raise ValueError("unsupported source wire")
            wires.append((a, b))
        elif command == "FLAG":
            flags.append((tuple(map(int, ts[1:3])), ts[3]))
        elif command == "SYMBOL":
            if ts[1] not in libraries: raise ValueError("missing official ASY")
            components.append({"symbol": ts[1], "xy": tuple(map(int, ts[2:4])), "orientation": ts[4], "attributes": [], "line": line_number})
        elif command == "SYMATTR":
            if not components: raise ValueError("attribute before symbol")
            name, value = raw.split(maxsplit=2)[1:]
            components[-1]["attributes"].append({"name": name, "value": value})
        elif command == "TEXT":
            # x y justification font-size are layout only; the literal payload
            # is retained separately, including escaped newlines and comments.
            payload = raw.split(maxsplit=5)[5]
            if not payload or payload[0] not in "!;": raise ValueError("unknown source text category")
            source_text.append({"kind": "directive" if payload[0] == "!" else "comment", "text": payload[1:]})
    contacts = {}
    for comp in components:
        attrs = {a["name"]: a["value"] for a in comp["attributes"]}
        if len(attrs) != len(comp["attributes"]) or not attrs.get("InstName"): raise ValueError("ambiguous source attributes")
        identity = attrs["InstName"]
        comp["identity"] = identity
        if identity in contacts: raise ValueError("duplicate source identity")
        points = []
        for pin in libraries[comp["symbol"]]["pins"]:
            x, y = pin["xy"]
            if comp["orientation"] == "R90": x, y = -y, x
            elif comp["orientation"] != "R0": raise ValueError("unsupported source orientation")
            points.append((comp["xy"][0] + x, comp["xy"][1] + y))
        contacts[identity] = points
    all_points = {p for segment in wires for p in segment} | {p for p, _ in flags} | {p for ps in contacts.values() for p in ps}
    # An interior/interior crossing with no explicit source contact is ambiguous.
    crossings = []
    for i, (a, b) in enumerate(wires):
        for c, d in wires[i + 1:]:
            if (a[1] == b[1]) == (c[1] == d[1]): continue
            h, v = ((a, b), (c, d)) if a[1] == b[1] else ((c, d), (a, b))
            p = (v[0][0], h[0][1])
            if on_segment(p, h) and on_segment(p, v) and p not in (a, b, c, d) and p not in all_points:
                crossings.append(p)
    if crossings: raise ValueError("ambiguous interior source crossings")
    graph = defaultdict(set)
    for segment in wires:
        points = sorted(p for p in all_points if on_segment(p, segment))
        for a, b in zip(points, points[1:]): graph[a].add(b); graph[b].add(a)
    flag_points = defaultdict(list)
    for point, label in flags: flag_points[label].append(point)
    for points in flag_points.values():
        for a, b in zip(points, points[1:]): graph[a].add(b); graph[b].add(a)
    components_of_point, groups = {}, []
    for point in sorted(all_points):
        if point in components_of_point: continue
        index = len(groups); found = set(); queue = [point]
        while queue:
            current = queue.pop()
            if current in found: continue
            found.add(current); queue.extend(graph[current] - found)
        for p in found: components_of_point[p] = index
        groups.append(found)
    terminals = defaultdict(list)
    for name, points in contacts.items():
        for order, point in enumerate(points, 1): terminals[components_of_point[point]].append((name, order))
    names, anonymous = {}, []
    for index, terms in terminals.items():
        labels = {label for point, label in flags if point in groups[index]}
        if len(labels) > 1: raise ValueError("conflicting literal source labels")
        if labels: names[index] = next(iter(labels))
        else: anonymous.append((tuple(sorted(terms)), index))
    for order, (_, index) in enumerate(sorted(anonymous), 1): names[index] = f"__n2s_anon_{order:03}"
    output = []
    for comp in components:
        library = libraries[comp["symbol"]]
        output.append({"instance": comp["identity"], "source_symbol": comp["symbol"],
                       "source_attributes": comp["attributes"], "stock_symbol_attributes": library["attributes"],
                       "terminals": [{"order": int(pin["SpiceOrder"]), "role": pin["PinName"],
                                      "net": names[components_of_point[point]]}
                                     for pin, point in zip(library["pins"], contacts[comp["identity"]], strict=True)]})
    return {"source_sha256": hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest(),
            "components": output, "source_text": source_text, "root_interface": "not_declared", "physical_lines": lines,
            "ambiguous_crossings": len(crossings), "terminal_count": sum(len(c["terminals"]) for c in output), "net_count": len(names)}
