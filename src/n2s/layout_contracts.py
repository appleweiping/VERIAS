"""Immutable source-required layout contracts. No placement or saved-file observation."""
from dataclasses import asdict, dataclass, fields, is_dataclass
import copy
import hashlib
import json


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def text_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()


def source_value(value):
    """Bind typed semantic payloads, not Canon.__str__/comparison-key aliases."""
    if is_dataclass(value):
        return {"type": type(value).__name__, "fields": [
            (f.name, source_value(getattr(value, f.name))) for f in fields(value)]}
    if isinstance(value, dict):
        return {"mapping": [(source_value(k), source_value(v)) for k,v in value.items()]}
    if isinstance(value, (list, tuple)):
        return {"type": type(value).__name__, "items": [source_value(v) for v in value]}
    if isinstance(value, (set, frozenset)):
        return {"type": type(value).__name__, "items": sorted((source_value(v) for v in value),key=canonical)}
    return {"type": type(value).__name__, "value": value if isinstance(value,(str,int,float,bool,type(None))) else str(value)}


def source_snapshot(c):
    return canonical({"devices": sorted((d.name, d.kind, tuple(d.pins.items()), source_value(d.model),
        tuple((k, source_value(v)) for k, v in d.params.items()), tuple(getattr(d, "params_raw", {}).items()),
        str(getattr(d, "mult", "")), getattr(d, "letter", None), tuple(getattr(d, "path", ())))
        for d in c.devices), "ports": list(c.ports), "interface_ports": [asdict(p) for p in c.interface.ports],
        "globals": sorted(c.globals), "interface": asdict(c.interface), "dialect": c.dialect,
        "models": source_value(c.models), "parameters": source_value(c.params),
        "device_records": source_value(sorted(c.devices,key=lambda d:d.name)),
        "options": source_value(c.options), "sim_context": source_value(c.sim_context),
        "directives": source_value(c.directives), "requires": source_value(c.requires),
        "device_schema": sorted((d.name, d.spiceprefix, d.pin_names, d.expr, d.blackbox, d.generic,
                                  d.kind_source, d.pin_params, d.refs, d.param_scope) for d in c.devices)})


def semantic_snapshot(ctx):
    # Bind every authoritative execution view consumed by eligibility/planning,
    # including indexes that can drift while the Circuit itself stays identical.
    return canonical({"stages": list(ctx.h.stage_ids),
        "units": source_value(ctx.h.units), "stage_of": source_value(ctx.h.stage_of),
        "kind_of": source_value(ctx.h.kind_of), "relations": source_value(ctx.h.relations),
        "supply": sorted(ctx.rm.supply), "ground": sorted(ctx.rm.ground),
        "rank": source_value(ctx.rank), "pairs": source_value(ctx.pairs0),
        "by": source_value(ctx.by), "infos": source_value(ctx.infos),
        "bias_split": source_value(getattr(ctx, "_r7_bias_split", None))})


@dataclass(frozen=True)
class ReferenceSourceBinding:
    source_sha256: str
    interpretation: str
    circuit_snapshot: str


def bind_reference_source(c, text, interpretation):
    if not text or not interpretation:
        raise ValueError("reference source binding requires actual source text and interpretation")
    return ReferenceSourceBinding(text_hash(text), str(interpretation), source_snapshot(c))


@dataclass(frozen=True)
class ReferenceRecord:
    reference: str
    outputs: tuple
    hosts: tuple
    stage: str
    bias_net: str
    kind: str
    ranks: tuple


@dataclass(frozen=True)
class ReferenceConventionOrigin:
    producer: str
    semantics: str
    edge: tuple


def convention_authority(ctx):
    return canonical({"stages":list(ctx.h.stage_ids), "units":source_value(ctx.h.units),
                      "stage_of":source_value(ctx.h.stage_of), "source":source_snapshot(ctx.c)})


def capture_rule_reference_origins(ctx, intent):
    """Called only at the trusted rule_intent return boundary, not by derivation."""
    core = [s for s in ctx.h.stage_ids if ctx.h.units[s].role not in ("bias", "reference", "aux")]
    if not core:
        return ()
    result = []
    for stage in ctx.h.stage_ids:
        if ctx.h.units[stage].role not in ("bias", "reference"):
            continue
        edge = (stage, "left_of", core[0])
        if sum(tuple(r) == edge for r in intent.relations) != 1:
            raise ReferenceBindingError("ambiguous rule reference convention origin")
        result.append(ReferenceConventionOrigin("rule_intent:bias-left-first-core:v1", convention_authority(ctx), edge))
    return tuple(result)


@dataclass(frozen=True)
class ReferenceContract:
    version: str
    mode: str
    status: str
    reason: str
    source: ReferenceSourceBinding
    semantics: str
    original_intent: str
    inventory: tuple
    records: tuple
    convention_origins: tuple

    @property
    def hash(self):
        return digest(asdict(self))


@dataclass(frozen=True)
class ReferenceIntentBinding:
    contract_hash: str
    original_digest: str
    adjusted_digest: str
    removed: tuple
    added: tuple


class ReferenceBindingError(ValueError):
    pass


class ReferenceCandidateRejected(ValueError):
    def __init__(self, reason, stage, contract_hash, facts=None):
        self.reason, self.stage, self.contract_hash = reason, stage, contract_hash
        self.facts = json.loads(canonical(facts or {}))
        super().__init__(f"{stage}: {reason}")

    def record(self):
        return dict(status="reference_layout_rejected", reason=self.reason,
                    failure_stage=self.stage, contract_hash=self.contract_hash, observed=self.facts)


class NoReferenceAdmissibleCandidate(RuntimeError):
    def __init__(self, pool):
        self.evidence = json.loads(canonical({"contract": asdict(pool.ctx.reference_contract),
            "application": asdict(pool.ctx.reference_intent_binding), "attempts": pool.attempts,
            "diagnostics": pool.reference_diagnostics, "stop_reason": pool.stop_reason,
            "n_attempts": len(pool.attempts), "n_routed_requests": pool.n_routed_requests,
            "n_unique": len(pool.cands), "n_eval": pool.n_eval,
            "n_computed": pool.ev.n_computed, "budget": asdict(pool.budget)}))
        super().__init__("No admissible reference-layout candidate: " + str(pool.stop_reason))


def required(ctx):
    return getattr(getattr(ctx, "reference_contract", None), "status", None) == "required"


def literal_external_feed(device, net):
    """A finite literal two-terminal feed with an actual external endpoint.

    This predicate adds no nonzero/positive operating-point assumption.
    """
    from .semantics import Canon
    from decimal import Decimal
    if (device.kind not in ("res", "isrc") or len(device.pins) != 2
            or net not in device.pins.values() or len(set(device.pins.values())) != 2):
        return False
    value = device.params.get("value")
    return (isinstance(value, Canon) and value.kind in ("num", "src")
            and isinstance(value.value, Decimal) and value.value.is_finite())


def derive_reference_contract(ctx, intent, source, mode="external_core_left", *, convention_origins=()):
    from .intent import reference_mirrors
    if mode not in ("legacy", "external_core_left"):
        raise ReferenceBindingError("unknown reference_layout_mode")
    if not isinstance(source, ReferenceSourceBinding) or source.circuit_snapshot != source_snapshot(ctx.c):
        raise ReferenceBindingError("missing or stale reference source binding")
    original = canonical(json.loads(intent.to_json()))
    inv = tuple(sorted(d.name for d in ctx.c.devices))
    def result(status, reason, records=()):
        return ReferenceContract("reference-v1", mode, status, reason, source,
                                 semantic_snapshot(ctx), original, inv, tuple(records), tuple(convention_origins))
    if mode == "legacy":
        return result("not_requested", "legacy")
    if intent.source != "rules":
        raise ReferenceBindingError("external reference requires source-derived rules intent")
    if intent.pair_axis != "vertical" or intent.flow_rtl:
        return result("not_applicable", "incompatible_direction")
    if intent.split_nets or intent.bias_nets or getattr(ctx, "_r7_bias_split", None):
        return result("not_applicable", "split_bias_distribution")
    edges = {}
    for a, rel, b in intent.relations:
        if rel in ("left_of", "right_of"):
            left, right = (a,b) if rel == "left_of" else (b,a)
            edges.setdefault(left,set()).add(right)
    visiting, visited = set(), set()
    def cyclic(node):
        if node in visiting: return True
        if node in visited: return False
        visiting.add(node)
        if any(cyclic(n) for n in edges.get(node,())): return True
        visiting.remove(node); visited.add(node)
        return False
    if any(cyclic(n) for n in tuple(edges)):
        return result("not_applicable", "conflicting_core_flow")
    c, h = ctx.c, ctx.h
    by = {d.name: d for d in c.devices}
    if len(by) != len(c.devices):
        raise ReferenceBindingError("duplicate source identity")
    active = {d.name for d in c.devices if d.kind in ("nmos", "pmos", "npn", "pnp", "subckt")}
    if any(d.kind in ("subckt", "npn", "pnp") for d in c.devices):
        return result("not_applicable", "unresolved_active_schema")
    rails = set(ctx.rm.supply) | set(ctx.rm.ground) | {"0"}
    candidates = reference_mirrors(c, rails)
    if not candidates:
        return result("not_applicable", "no_external_reference")
    nonbias = {d for d in active if d in h.stage_of and h.units[h.stage_of[d]].role not in ("bias", "reference", "aux")}
    if active - set(h.stage_of):
        return result("not_applicable", "unknown_stage_ownership")
    records = []
    for ref, outputs in candidates:
        r = by[ref]; n = r.pins.get("g"); stage = h.stage_of.get(ref)
        if set(r.pins) not in ({"d", "g", "s"}, {"d", "g", "s", "b"}):
            return result("not_applicable", "unresolved_terminal_schema")
        if stage is None or h.units[stage].role not in ("bias", "reference") or set(h.units[stage].devices) != {ref}:
            return result("not_applicable", "non_singleton_reference_stage")
        fed = any(p.name == n and p.source == "declared" for p in c.interface.ports)
        for d in c.devices:
            fed = fed or literal_external_feed(d, n)
            for role, net in d.pins.items():
                if net != n or d.name == ref:
                    continue
                if d.kind in ("nmos", "pmos"):
                    if role != "g" or set(d.pins) not in ({"d", "g", "s"}, {"d", "g", "s", "b"}):
                        return result("not_applicable", "non_gate_contact")
                elif d.kind not in ("res", "isrc", "cap") or len(d.pins) != 2:
                    return result("not_applicable", "unresolved_contact_schema")
        if not fed:
            return result("not_applicable", "unproved_reference_excitation")
        if any(ref in p for p in ctx.pairs0.all_pairs()) or any(ref in s for s in intent.stacks):
            return result("not_applicable", "reference_source_composite")
        host_stages = {h.stage_of[o] for o in outputs if o in h.stage_of and h.units[h.stage_of[o]].role not in ("bias", "reference", "aux")}
        hosts = tuple(sorted(tuple(sorted(d for d in h.units[s].devices if d in active)) for s in host_stages))
        covered = {d for members in hosts for d in members}
        if not hosts or covered != nonbias:
            return result("not_applicable", "incomplete_active_core_coverage")
        group_of = intent.group_of()
        if any(group_of.get(ref) == group_of.get(o) and group_of.get(ref) is not None for o in outputs):
            return result("not_applicable", "reference_merged_with_output")
        # Rules generate exactly this incidental convention. Any other relation
        # involving the reference is explicit/conflicting evidence, never erased.
        core = [s for s in h.stage_ids if h.units[s].role not in ("bias", "reference", "aux")]
        incidental = (stage, "left_of", core[0]) if core else None
        involving = [tuple(x) for x in intent.relations if stage in (x[0], x[2])]
        if involving != ([incidental] if incidental else []):
            return result("not_applicable", "conflicting_reference_relations")
        origins = [o for o in convention_origins if o.edge == incidental]
        if (len(origins) != 1 or origins[0].producer != "rule_intent:bias-left-first-core:v1"
                or origins[0].semantics != convention_authority(ctx)):
            raise ReferenceBindingError("missing or stale explicit rule convention provenance")
        rank = tuple(sorted(((name, ctx.rank[name]) for name in (ref, *outputs)), key=lambda v: v[1]))
        records.append(ReferenceRecord(ref, tuple(outputs), hosts, stage, n, r.kind, rank))
    if not records:
        return result("not_applicable", "no_complete_reference")
    return result("required", "proved_external_complete_core", sorted(records, key=lambda r: dict(r.ranks)[r.reference]))


def reference_intent(contract, intent, ctx):
    from .intent import Intent
    original = canonical(json.loads(intent.to_json()))
    if original != contract.original_intent:
        raise ReferenceBindingError("reference adjustment requires original intent")
    data = json.loads(original); removed, added = [], []
    if contract.status == "required":
        core = [s for s in ctx.h.stage_ids if ctx.h.units[s].role not in ("bias", "reference", "aux")]
        for rec in contract.records:
            origins = [o for o in contract.convention_origins if o.edge == (rec.stage,"left_of",core[0])]
            if len(origins) != 1 or origins[0].semantics != convention_authority(ctx):
                raise ReferenceBindingError("missing authorized relation origin")
            edge = list(origins[0].edge)
            data["relations"].remove(edge); removed.append(tuple(edge))
            for members in rec.hosts:
                s = ctx.h.stage_of[members[0]]; edge = [rec.stage, "left_of", s]
                if edge not in data["relations"]:
                    data["relations"].append(edge); added.append(tuple(edge))
    adjusted = Intent(**data)
    binding = ReferenceIntentBinding(contract.hash, text_hash(original),
        text_hash(canonical(json.loads(adjusted.to_json()))), tuple(removed), tuple(added))
    return adjusted, binding


def validate_reference_context(ctx, intent=None):
    contract = getattr(ctx, "reference_contract", None)
    if contract is None:
        return
    binding = ctx.reference_intent_binding
    if (contract.source.circuit_snapshot != source_snapshot(ctx.c) or contract.semantics != semantic_snapshot(ctx)
            or binding.contract_hash != contract.hash or binding.original_digest != text_hash(contract.original_intent)):
        raise ReferenceBindingError("stale reference source/original intent binding")
    from .intent import Intent
    expected, rebuilt = reference_intent(contract, Intent(**json.loads(contract.original_intent)), ctx)
    if rebuilt != binding:
        raise ReferenceBindingError("invalid reference intent delta")
    current = intent if intent is not None else ctx.reference_search_intent
    if text_hash(canonical(json.loads(current.to_json()))) != binding.adjusted_digest:
        raise ReferenceBindingError("stale adjusted reference intent")


def observation_passes(contract, text, observation):
    return (isinstance(observation, dict) and observation.get("status") == "passed"
            and observation.get("contract_hash") == contract.hash
            and observation.get("text_sha256") == text_hash(text))
