"""Read-only master measurement and strict external-netlist handoff utilities."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
import hashlib
import math
from pathlib import Path

from .virtuoso import MappingError, _q


def measurement_script(mapping, dump_path, support_path):
    """Measure configured identities without choosing terminals or confirming a PDK."""
    lines = [f"load({_q(support_path)})",
             f"when(isFile({_q(dump_path)}) error(\"Choose a new measurement file\\n\"))"]
    for key, spec in sorted(mapping['masters'].items()):
        fields = [spec.get(k) for k in ('library', 'cell', 'view')]
        if not all(isinstance(v, str) and v for v in fields):
            raise MappingError(f"Configure master identity before measurement: {key}")
        lines.append('n2sMeasureMaster(' + ' '.join(_q(v) for v in [*fields, key, str(dump_path)]) + ')')
    return '\n'.join(lines) + '\n'


def apply_measurements(mapping, text):
    """Import actual TSV; keep confirmation/CDF decisions with the laboratory."""
    identities, boxes, pins = {}, {}, {}
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split('\t'); kind, key = fields[:2]
        if key not in mapping['masters']:
            raise MappingError(f"Unexpected measured master {key}")
        try:
            if kind == 'MASTER' and len(fields) == 5:
                if key in identities: raise MappingError(f"Duplicate master measurement: {key}")
                identities[key] = fields[2:]
            elif kind == 'BBOX' and len(fields) == 6:
                if key in boxes: raise MappingError(f"Duplicate bbox measurement: {key}")
                boxes[key] = list(map(float, fields[2:]))
            elif kind == 'PIN' and len(fields) == 6:
                address = key, fields[2], int(fields[3])
                if address in pins: raise MappingError(f"Duplicate pin measurement: {address}")
                pins[address] = list(map(float, fields[4:]))
            else:
                raise MappingError(f"Unknown/malformed measurement record: {kind}")
        except (ValueError, IndexError) as exc:
            raise MappingError(f"Malformed measurement: {line}") from exc
    result = deepcopy(mapping)
    for key, spec in result['masters'].items():
        if identities.get(key) != [spec.get(k) for k in ('library', 'cell', 'view')]:
            raise MappingError(f"Measured identity differs from configured master: {key}")
        box = boxes.get(key)
        if not box or not all(math.isfinite(v) for v in box) or box[0] >= box[2] or box[1] >= box[3]:
            raise MappingError(f"Missing/invalid measured bbox: {key}")
        actual_terms = {term for master, term, index in pins if master == key}
        if actual_terms != {pin.get('terminal') for pin in spec['pins'].values()}:
            raise MappingError(f"Measured terminal set differs from explicit role map: {key}")
        spec['bbox'] = box
        for role, pin in spec['pins'].items():
            address = key, pin.get('terminal'), pin.get('access_index', 0)
            xy = pins.get(address)
            if xy is None or not all(math.isfinite(v) for v in xy):
                raise MappingError(f"Missing/invalid selected measured pin: {key}.{role}")
            pin['xy'] = xy
        spec['measurement_sha256'] = hashlib.sha256(text.encode()).hexdigest()
    return result


def audit_netlist(reference_text, actual_text, *, reference_top=None, actual_top=None,
                  binding=None, dialect='hspice', reference_file=None, actual_file=None):
    """Audit supplied decks, without claiming they were produced by a native tool.

    Binding is native/output -> reference for both nets and devices. The lab's
    netlister must emit a supported dialect with model/context cards intact.
    """
    from ..netlist import parse_top
    from ..graph import verify
    def parse(text, name, top, file):
        context = dict(file=str(file), base_dir=Path(file).resolve().parent) if file else {}
        return parse_top(text, name, top=top, profile='r3', dialect=dialect, title=False, **context)
    reference = parse(reference_text, 'reference', reference_top, reference_file)
    actual = parse(actual_text, 'native', actual_top, actual_file)
    binding = binding or {'nets': {n: n for n in actual.nets()}}
    verdict = asdict(verify(reference, actual, binding=binding))
    wanted = [(p.name, p.direction) for p in reference.interface.ports]
    rename = binding.get('nets', {})
    got = [(rename.get(p.name, p.name), p.direction) for p in actual.interface.ports]
    complete = bool(reference.ledger.complete and actual.ledger.complete)
    return dict(netlist_contract_ok=bool(verdict['verified'] and complete and wanted == got),
                input_complete=complete, ordered_ports_ok=wanted == got, expected_ports=wanted,
                actual_ports=got, verdict=verdict, native_execution='not_run', native_netlist_verified=False,
                provenance='Supplied deck comparison only; native execution must be evidenced separately.')
