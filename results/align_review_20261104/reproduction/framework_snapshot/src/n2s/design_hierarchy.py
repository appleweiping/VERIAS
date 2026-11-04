"""Explicit design hierarchy, separate from the inferred functional blocks in hierarchy.py.

Definitions retain local names and ordered ports. Instances retain their own path, bindings and parameter scope.
Views expose one scope or a controlled expansion of it; the original definitions are never replaced by a flat
netlist. Only numeric bindings that would lose their source scope are specialized in a materialized view.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, field
from decimal import Decimal

from .netlist import (Circuit, Device, _choose_top, _copy_deck_fields, _deck_ctx, _declared_interface,
                      _holder_for, flatten_circuit, parse_netlist, to_canon)
from .spice import params as P


@dataclass
class Definition:
    name: str
    ordered_ports: tuple
    devices: tuple
    defaults: dict
    local_params: dict
    local_nets: tuple
    global_nets: tuple


@dataclass
class Instance:
    path: tuple
    cell: str
    ordered_ports: tuple
    port_map: dict
    net_map: dict
    raw_overrides: dict
    effective_params: dict
    unresolved_params: dict
    multiplicity: Decimal = Decimal(1)
    children: list = field(default_factory=list)
    _scope: object = field(default=None, repr=False)
    _mchain: tuple = field(default=(), repr=False)


@dataclass
class HierarchyView:
    design: "HierarchicalDesign"
    instance_path: tuple
    circuit: Circuit
    visible_instances: dict  # local display instance name -> full design instance path
    expanded_paths: frozenset

    def expand(self, *paths):
        """Expand the listed full instance paths, retaining all previous expansion decisions."""
        wanted = set(self.expanded_paths)
        wanted.update(self.design.path(p) for p in paths)
        return self.design.view(self.instance_path, expanded_paths=wanted)


class HierarchicalDesign:
    def __init__(self, deck, top=None):
        self.deck = deck
        self.dialect = deck.dialect
        self._ctx = _deck_ctx(deck)
        self.globals = frozenset(self._ctx.globals)
        self._global_params = dict(self._ctx.params)
        self._case_sensitive = self.dialect == "spectre"
        self.definitions = {}
        cells = dict(deck.subckts)
        self.root_whole_deck = bool(top is None and deck.devices)
        if top is None and deck.devices:
            root_name = deck.name
            while root_name in cells:
                root_name += "__top"
            cells[root_name] = deck
            self._holder = deepcopy(deck)
        else:
            cell = _choose_top(deck, deck.name, top)
            root_name = cell.name
            self._holder = _holder_for(deck, cell, deck.name)
        self._cells = cells
        self._cell_keys = {self._key(k): k for k in cells}
        for name, cell in cells.items():
            nets = {n for d in cell.devices for n in d.pins.values()} | set(cell.ports)
            self.definitions[name] = Definition(
                name, tuple(cell.ports), tuple(deepcopy(cell.devices)),
                dict(getattr(cell, "defaults", {})), dict(getattr(cell, "local_params", {})),
                tuple(sorted(n for n in nets if not self._is_global(n))),
                tuple(sorted(n for n in nets if self._is_global(n))))
        self.instances = {}
        global_scope = P.Scope(path="<top>", local=self._global_params)
        rootdef = self.definitions[root_name]
        rootscope = global_scope if cells[root_name] is deck else P.Scope(
            path=root_name + "/", local=rootdef.local_params, defaults=rootdef.defaults,
            parent=global_scope, cell=root_name)
        self.root = self._instantiate((), root_name, {p: p for p in rootdef.ordered_ports}, {},
                                      rootscope, (), ())
        self._flat = None

    @staticmethod
    def path(value):
        return tuple(x for x in value.split("/") if x) if isinstance(value, str) else tuple(value)

    def _key(self, name):
        return name if self._case_sensitive else name.lower()

    def _is_global(self, name):
        return name == "0" or self._key(name) in {self._key(n) for n in self.globals} or (
            self.dialect in ("hspice", "spectre") and name.endswith("!"))

    def _value(self, text, scope):
        return P.evaluate_both(str(getattr(text, "text", text)), scope, self._global_params,
                               self.dialect, self.deck.options)[0]

    def _instantiate(self, path, cellname, port_map, overrides, scope, mchain, stack):
        if cellname in stack:
            raise ValueError(f"recursive hierarchy: {'/'.join(path)} -> {cellname}")
        definition = self.definitions[cellname]
        nets = set(definition.local_nets) | set(definition.global_nets)
        netmap = {n: port_map[n] if n in port_map else n if self._is_global(n) or not path
                  else "/".join(path + (n,)) for n in nets}
        names, cursor = set(), scope
        while cursor is not None:
            names.update(cursor.defaults)
            names.update(cursor.local)
            names.update(cursor.instance)
            cursor = cursor.parent
        effective, unresolved = {}, {}
        for key in sorted(names):
            try:
                effective[key] = self._value(key, scope)
            except P.ParamError as exc:
                unresolved[key] = str(exc)
        if self.dialect == "ngspice":
            multiplicity = mchain[0] if mchain else Decimal(1)
        else:
            multiplicity = Decimal(1)
            for m in mchain:
                multiplicity *= m
        node = Instance(path, cellname, definition.ordered_ports, dict(port_map), netmap, dict(overrides),
                        effective, unresolved, multiplicity, _scope=scope, _mchain=mchain)
        self.instances[path] = node
        for dev in definition.devices:
            if dev.kind != "subckt":
                continue
            target = self._cell_keys.get(self._key(str(dev.model)))
            if target is None:
                raise ValueError(f"{'/'.join(path + (dev.name,))}: undefined subcircuit {dev.model!r}")
            childdef = self.definitions[target]
            actual = list(dev.pins.values())
            if len(actual) != len(childdef.ordered_ports):
                raise ValueError(f"{dev.name}: {len(actual)} connections for {len(childdef.ordered_ports)} ports")
            childpath = path + (dev.name,)
            raw = dict(dev.params_raw or dev.params)
            newchain = mchain + ((self._value(raw["m"], scope),) if "m" in raw else ())
            childscope = P.Scope(path="/".join(childpath) + "/", parent=scope, cell=target,
                                 instance={k: v for k, v in raw.items() if k != "m"},
                                 local=childdef.local_params, defaults=childdef.defaults)
            child = self._instantiate(childpath, target,
                                      dict(zip(childdef.ordered_ports, (netmap[n] for n in actual))),
                                      raw, childscope, newchain, stack + (cellname,))
            node.children.append(child.path)
        return node

    def flatten(self):
        """Strict reference expansion; returned copies can be edited without mutating the hierarchy."""
        if self._flat is None:
            self._flat = to_canon(flatten_circuit(deepcopy(self._holder)))
            if self.root.cell in self._flat.subckts:
                self._flat.subckts[self.root.cell].drawn = True
        return deepcopy(self._flat)

    def view(self, instance_path=(), *, depth=0, expanded_paths=()):
        """A local scope page. depth=0 keeps child instances opaque; None expands all descendants.
        Explicit expanded_paths are full design paths; their ancestors are expanded automatically."""
        path = self.path(instance_path)
        node = self.instances[path]
        if depth is not None and depth < 0:
            raise ValueError("depth must be nonnegative or None")
        expanded = set()
        for p0 in expanded_paths:
            p = self.path(p0)
            if p not in self.instances or p[:len(path)] != path:
                raise KeyError(p)
            expanded.update(p[:i] for i in range(len(path) + 1, len(p) + 1))
        flat = self.flatten()
        bypath = {d.path: d for d in flat.devices}
        result = Circuit(name=self.deck.name if not path else "/".join(path), devices=[],
                         ports=list(node.ordered_ports))
        _copy_deck_fields(flat, result)
        result.__dict__["_deck"] = self._ctx
        visible = {}

        def visit(current, maps, relative, level):
            definition = self.definitions[current.cell]
            for source in definition.devices:
                fullpath = current.path + (source.name,)
                displaypath = relative + (source.name,)
                name = "/".join(displaypath)
                if source.kind != "subckt":
                    dev = deepcopy(bypath[fullpath])
                    from .semantics import effective_params
                    dev.params_raw = effective_params(dev)
                    dev.params = dict(dev.params_raw)
                    values = dict(dev.__dict__.get("_pvalues", {}))
                    for k in dev.specialized_params:
                        if k in values:
                            _, number, scope = values[k]
                            values[k] = (dev.params_raw[k], number, scope)
                    dev.__dict__["_pvalues"] = values
                    dev.name, dev.path = name, displaypath
                    dev.pins = {pin: maps[net] for pin, net in source.pins.items()}
                    # Reference paths in the original expansion are absolute; a page exposes relative paths.
                    for relation in ("ctrl", "l", "i_branches"):
                        if relation not in dev.refs:
                            continue
                        value = dev.refs[relation]
                        dev.refs[relation] = tuple(value[len(path):]) if relation == "ctrl" else [
                            tuple(v[len(path):]) for v in value]
                    if "v_nodes" in dev.refs:
                        dev.refs["v_nodes"] = [maps[n] for n in source.refs["v_nodes"]]
                    result.devices.append(dev)
                    continue
                child = self.instances[fullpath]
                portmap = dict(zip(child.ordered_ports, (maps[n] for n in source.pins.values())))
                if depth is None or level < depth or fullpath in expanded:
                    expanded.add(fullpath)
                    childdef = self.definitions[child.cell]
                    childmap = {n: portmap[n] if n in portmap else n if self._is_global(n)
                                else "/".join(displaypath + (n,))
                                for n in (*childdef.local_nets, *childdef.global_nets)}
                    visit(child, childmap, displaypath, level + 1)
                else:
                    # Bind the opaque instance's complete visible environment before its parent scope disappears.
                    # Its internal definitions still contain original expressions and local parameter declarations.
                    global_scope = P.Scope(path="<top>", local=self._global_params)
                    raw = {}
                    for k, v in child.effective_params.items():
                        try:
                            global_value = self._value(k, global_scope)
                        except P.ParamError:
                            global_value = None
                        if v != global_value:
                            raw[k] = str(v)
                    for k, value in child.raw_overrides.items():
                        if k in child.unresolved_params:
                            raw[k] = str(value)
                    if child._mchain:
                        raw["m"] = str(child.multiplicity)
                    dev = Device(name, "subckt", portmap, model=child.cell, params=dict(raw), path=displaypath,
                                 letter="X", pin_names=child.ordered_ports, params_raw=dict(raw),
                                 kind_source="definition", dialect=self.dialect)
                    result.devices.append(dev)
                    visible[name] = fullpath

        rootdef = self.definitions[node.cell]
        visit(node, {n: n for n in (*rootdef.local_nets, *rootdef.global_nets)}, (), 0)
        # Keep exactly the definitions needed by opaque instances. A fully expanded view has no active definitions.
        needed = set()
        def require(cell):
            if cell in needed:
                return
            needed.add(cell)
            for d in self.definitions[cell].devices:
                if d.kind == "subckt":
                    require(self._cell_keys[self._key(str(d.model))])
        for p in visible.values():
            require(self.instances[p].cell)
        result.subckts = {k: deepcopy(self._cells[k]) for k in needed}
        if not path and self.root_whole_deck:
            # An undeclared deck body is distinct from a real zero-port cell.
            # Actual drawn boundary terminals remain the renderer's evidence.
            result.interface = deepcopy(flat.interface)
            result.interface.source = "inferred"
            result.interface.ports = []
        else:
            result.interface = _declared_interface(node.ordered_ports, result, self._ctx.pin_dirs, self.dialect)
        result.hierarchy = {}
        result.meta["explicit_hierarchy"] = {"instance_path": list(path), "cell": node.cell,
                                              "visible_instances": {n: list(p) for n, p in visible.items()}}
        return HierarchyView(self, path, to_canon(result), visible, frozenset(expanded))

    def stats(self):
        counts = Counter(n.cell for p, n in self.instances.items() if p)
        return {"root_cell": self.root.cell, "definition_count": len(self.definitions),
                "instance_count": len(self.instances) - 1,
                "max_instance_depth": max(map(len, self.instances)),
                "ordered_ports": list(self.root.ordered_ports), "global_nets": sorted(self.globals),
                "instances_per_definition": dict(sorted(counts.items())),
                "flat_device_count": len(self.flatten().devices)}

    def to_dict(self):
        """JSON-safe explicit IR for inspection and page navigation; source expressions stay alongside bindings."""
        def texts(values):
            return {k: str(getattr(v, "text", v)) for k, v in values.items()}
        return {"schema": "n2s.explicit_hierarchy.v1", "stats": self.stats(), "definitions": {
            name: {"ordered_ports": list(d.ordered_ports), "defaults": texts(d.defaults),
                   "local_params": texts(d.local_params), "local_nets": list(d.local_nets),
                   "global_nets": list(d.global_nets), "elements": [
                       {"name": e.name, "kind": e.kind, "pins": dict(e.pins), "model": str(e.model),
                        "params_raw": texts(e.params_raw or e.params)} for e in d.devices]}
            for name, d in self.definitions.items()}, "instances": [
                {"path": list(n.path), "cell": n.cell, "ordered_ports": list(n.ordered_ports),
                 "port_map": dict(n.port_map), "net_map": dict(n.net_map),
                 "raw_overrides": texts(n.raw_overrides), "effective_params": texts(n.effective_params),
                 "unresolved_params": dict(n.unresolved_params), "multiplicity": str(n.multiplicity),
                 "children": [list(p) for p in n.children]} for n in self.instances.values()]}


def parse_design(text, name="circuit", *, top=None, **kwargs):
    """Parse an explicit hierarchical design without using inferred functional blocks as source hierarchy."""
    kwargs.pop("profile", None)
    kwargs.pop("flatten", None)
    deck = parse_netlist(text, name, flatten=False, **kwargs)
    return HierarchicalDesign(deck, top)


def flatten_view(view):
    """Expand the actual materialized view, including any edits to its instance port bindings."""
    circuit = deepcopy(view.circuit)
    # Re-evaluate actual view text under the materialized scopes. Existing Canon values are caches from the
    # original instance; retaining them would hide an edited override when expanding a copied definition.
    for group in [circuit.devices, *(cell.devices for cell in circuit.subckts.values())]:
        for dev in group:
            dev.params = {k: str(getattr(v, "text", v)) for k, v in (dev.params_raw or dev.params).items()}
    return to_canon(flatten_circuit(circuit))


def verify_view(view):
    """Compare controlled expansion with a direct expansion of the same instance scope, including attributes."""
    from .graph import verify
    direct = view.design.view(view.instance_path, depth=None).circuit
    expanded = flatten_view(view)
    return verify(direct, expanded)


__all__ = ["Definition", "Instance", "HierarchyView", "HierarchicalDesign", "parse_design", "flatten_view",
           "verify_view"]
