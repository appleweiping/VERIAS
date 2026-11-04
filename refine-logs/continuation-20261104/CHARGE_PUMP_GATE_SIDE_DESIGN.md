# A100: inferred convergence sink gate direction

2026-11-04. Frozen bounded Astra design, same-family/provisional. Companion actual
pixel review: `CHARGE_PUMP_PILOT02_LAYOUT_REVIEW.md`. Root approved this amendment.

## Scope and cause

Pilot02 has coherent left PU / right PD cones and a common output, but NOR I10 is
left of its M9 load and points right. `probe/m3/place.py:block_leaf_specs` supplies
the same local gate-before-load precedence for both sides of the unmirrored sink.
The existing sink A/B classification already supplies the missing direction.

Only `place.py`, new focused tests and the hierarchy runner's explicit opt-in are
needed. Do not change intent inference, stage membership, cost weights, source,
parser, symbols, native checks or legacy search order. R2, declared convergence,
default/explicit-off and nontriggering cases retain their prior specifications,
cache keys, geometry and default metadata.

## Activation and evidence guard

The runner explicitly requests this amendment only after its current call to
`converging_paths(..., infer_undeclared=True)` succeeds. The core must require all
of the following, not merely `layout_only` or `_r7_glyph_face`:

- Explicit opt-in for the amendment; arrangement source is `intent_converge`.
- Current source interface is inferred and has no formal ports. Declared-empty
  and any declared/nonempty interface never qualify.
- Current A099 report has requested/applied/layout_only true and contains its
  actual inferred `anchors`, complete anchor `incidences`, two `reachability`
  sets, cone sets and the sink identifier. The two controls are distinct; output
  devices name the actual PMOS/NMOS drain pair on the actual output anchor.
- Reported anchor incidence lists still equal those obtained from the current
  circuit (device, kind, physical/formal role). The recorded sink and sink device
  set agree with the current hierarchy and `_r7_converge_sink` tuple. The A/B sink
  sets are disjoint. Missing, inconsistent or stale evidence declines the amendment.

Bind the explicit enabling step to the current circuit's immutable device/pin and
gate-formal-role signature and to that report/sink. The runner may use a small
public helper in place.py to arm this context after the successful A099 call.
Store the signature only as amendment provenance; recheck it before constructing
the specs. If context is reused after a source/topology or role-map change, decline
and record the stale-evidence reason. This needs no new source interface or source
data restoration. Default calls need not create any new metadata. The helper/API
name is free; the above authority and freshness contract is fixed.

## Eligible gate and ordering

For each gate inside the shared sink, inspect its actual output-net incidences.
The originating glyph's own recognized output is allowed. Every other incident
terminal must be a supported actual read role: MOS gate or an input role reported
by `gate_pins` for a recognized gate cell. An arbitrary subcircuit pin, another
driver, passive terminal, unknown role or rail output declines this amendment for
that gate. Do not infer direction from the symbol/master/name spelling.

Require at least one reader. The gate and **all actual readers**, including those
outside the current block if any, must be in the same block and have the same
unique A/B sink side. Mixed/absent sides or an external reader decline. This
condition must not inspect only the convenient subset of same-block loads.

- A side: desired world order is gate, then its loads.
- B side: desired world order is loads, then gate.
- Convert this pair to local leaf order by reversing exactly once if the current
  block is mirrored. Feed the result into the existing `prec` tuple and weights.
- Every non-sink or declined gate keeps the previous precedence behavior. Do not
  globally replace the historical subcircuit load predicate as part of this patch.
- Keep `_face_glyphs` unchanged: it chooses orientation from actual placed readers.
  No forced flip, changed pin order or terminal backfill is permitted.

Record applied gate/load/side/world-order/local-order evidence and decline reasons
only for the explicitly requested amendment. LeafSpec already keys `prec`; no
separate weight or alternative solver is needed.

## Tests and next actual run

Test A/B gates under mirrored/unmirrored sink blocks; complete reader detection;
mixed-side, external, passive, unknown, second-driver and absent-side declines;
missing/stale inferred evidence; declared-empty and ordinary declared cases;
non-sink behavior; rename invariance; default and explicit-off byte/key stability.
A small actual saved/readback positive must retain physical ports and terminal
identity while the B gate faces its leftward load. Source/saved/native gates remain
unchanged. The separate charge-pump C/M card-letter guard is an A098 obligation.

After freeze, sc_bench_layout runs one fresh pilot03 with the same five pages and
same per-page 1 unique / 64 attempts / 180 seconds budget, preserving pilots01/02.
Require actual source/saved/native35/130, full attributes, physical bulks/cap ends,
ordered child interfaces, GND distinct from 0, exact letters and zero visibility
defects. Review actual pixels for NOR on the PD-input side of its load without new
interleaving. No success claim follows merely from the new precedence.

Long same-half mirror wires remain a documented difference from the official
adjacent pairs. Full overview plus PU/PD detail views must retain both endpoints;
no cropped/reassembled topology or exact official-layout claim. This amendment
does not authorize a new pair-compaction template or a larger candidate budget.

Ownership: convergence_impl owns place.py and new tests; sc_bench_layout owns the
runner opt-in and pilot03; open_pdk_executor owns the separate A098 letter closure.
