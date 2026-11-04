"""Probe-engine configuration and the component flags of METHOD_V3 §3.  Port target: `n2s/config.py` EngineConfig
fields + `n2s/ablation.py` N2S_ABL flags (WP-F).

Fixed now and never tuned (METHOD_V3 §6.1): K_max 16, the seeds, the budgets (8 arrangement-stage evaluations,
E_move 12, E_lab 8, E = 28), lambda = 1 (a label symbol costs one crossing), the bends cap 2, W_LVL, N_prox 256.
Every §3 row is one flag that changes exactly one field (`FLAGS`; test_M3_flags).
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace

TWIN_MIXES = ("3rand", "3beam", "3part", "3prox", "part+rand+beam", "prox+beam+part", "zlo+zlm+prox", "zl+2rand")
DEFAULT_TWIN_MIX = "prox+beam+part"      # provisional until the 10-23 choice on T (§2.4); recorded in every row

# latency bonus with the round-2 constants and no proxy (§2.7): S 73, M 11, L 4 (XL: as L)
BONUS_R2 = {"S": 73, "M": 11, "L": 4, "XL": 4}


@dataclass(frozen=True)
class ProbeConfig:
    # search budget (§2.7)
    n_slots: int = 3                  # proposal slots besides ZS
    seeds_per_slot: int = 2
    E_move: int = 12
    E_lab: int = 8
    snapshot_at: int = 12             # Z-twin-E / M10 / M12 prefix rows
    bonus: str = "none"               # 'none' | 'dE' (twin latency bonus to the move stage)
    twin_mix: str = DEFAULT_TWIN_MIX
    # components (§3.1); defaults = the full method
    flat: bool = False                # M2 ablation: flat CP-SAT (C_flat8)
    align_rows: str = "flow_level"    # M3: 'flow_level' | 'local'
    noorder: bool = False             # M4a
    norailrow: bool = False           # M4b
    gate_side: str = "heuristic"      # M5: 'heuristic' | 'none'
    bulk4: bool = False               # M6: 4-terminal MOS everywhere
    sym: str = "hard_soft"            # M7: 'hard_soft' | 'off' | 'soft_all'
    arrangements: bool = True         # M8: False = C_struct8 (ZS x 8 seeds)
    zs_slot: bool = True              # M9: False = the ZS slot becomes a fourth generator slot
    moves: str = "on"                 # M10: 'on' | 'reassign' | 'bguard' (redesign)
    rrr_iters: int = 4                # M11
    labels: str = "on"                # M12: 'on' | 'reassign' | 'g_free_full' (redesign)
    score: str = "xl"                 # M13: 'xl' = (K, S); 'published' (legacy re-select only)
    rung0: bool = False               # M14: rung 0 only
    gate: str = "strict"              # verification gate of the probe engine (round-2 strict; implies nobulk)
    tie: str = "post"                 # M15: 'post' | 'none' | 'pre' (redesign: tie-break before labels, E_lab 4+4)
    direction: bool = True            # M16: mirror so signal flows left -> right
    decorate: bool = True             # M17: satellite + band rule
    decorate_band: bool = True        # M17 redesign 'satellites only' = False
    coaxial: bool = False             # round 4: band blocks with pairs share the host block's symmetry axis
    label_port: str = "drop"          # round 4 'keep': a port net drawn by labels keeps one port terminal
    port_bar: bool = False            # round 4 (mentor): port terminals stay off gate bars (realize._bar_corridors)
    rail_bus: bool = False            # round 5: rail pins of one row joined by one bus with one glyph (designer style)
    port_outward: bool = False        # round 5: port terminals leave their net away from the drawing's centre line
    inv_cols: bool = False            # round 5: CMOS inverters (complementary pair, shared drain and gate) in one column
    series_cols: bool = False         # round 6: a lone device stacked over / under its only same-kind series partner
    xc_inner: bool = False            # round 7: a cross-coupled mirror pair drawn nearest its symmetry axis
    face_lock: bool = False           # round 7: a facing current mirror is not flipped apart by a flip move
    split_stack: bool = False         # round 7: a split transistor (Mx / Mxs) drawn as one stack, one gate side
    rail_aware: bool = False          # round 7: leaf placement sees the role map's rails (vps), not names only
    inv_column: bool = False          # round 7 (R4): inverter-like column drawn about the line through input and output
    bias_tee: bool = False            # round 7 (R4 c): a bias-tee resistor vertical, its bias pin at the top / bottom
    stage_row: bool = False           # round 7 (rf R2): same-kind mirror pairs on one differential drain pair, one row
    quad: bool = False                # round 7 (rf R4): a commutating quad's two local pairs side by side, nested axes
    port_tap: bool = False            # round 6: a pin between two stacked devices tapped from the middle of their wire
    body_source: bool = False         # round 6: bulk tied to the device's own source drawn by the body-tied glyph
    port_axis: bool = False           # round 7: port sides judged against the pins' own symmetry axis; bias bars kept
    body_final: bool = False          # round 7: the chosen placement redrawn with the body-tied glyph (bulk = source)
    label_free: bool = False          # round 7 (cmp-place A): intent label nets carry no wire length in the leaf model
    # (cmp-place: label_free / keep_halves / bridge_axis shape the leaves of intent proposals only - leaf_spec conv)
    keep_halves: bool = False         # round 7 (cmp-place B): mirror pairs keep their halves (leaf + compose)
    bridge_axis: bool = False         # round 7 (cmp-place E): a device bridging the two halves sits on the axis
    rail_runs: bool = False           # round 7: a rail bus only over a run of rail pins with no other net's pin between
    rail_tees: bool = False           # round 7: before the all-label fallback, the ladder with a local rail glyph per pin
    rail_label_rungs: bool = False    # round 7: then rail pins as labels with the signal nets still wired
    rail_intent: bool = False         # round 7: those rail rungs only for intent-compiled arrangements (and their moves)
    sc_ladder: bool = False           # round 7: switch / capacitor network without amplifier drawn as a ladder template
    glyph_ports: bool = False         # round 7 (glyphio): a port driven only by a gate glyph leaves beyond its net
    gate_flip: bool = False           # round 7 (logicloop / converge): gate glyphs follow the placement's flips
    ds_rail: bool = False             # round 7 (generality): failed routed rung redrawn with Repr.ds_rail (D = S tie)
    size_text: bool = False           # round 7 (generality): w / l written as plain numbers shown as written
    quiet_cards: bool = False         # round 7 (generality): type-only .model cards carried by their devices, no box
    rail_prune: bool = False          # round 7 (generality follow-up): a rail glyph the router could not join is removed
    # round 7 (generality follow-up): a rail glyph attached to no device pin (no wire, pin or bus attached, or only a
    # label of its own) counts as a severe visual defect in the designer key (drawing.measure 'float_rails',
    # DesignerPool.key), weighted so that such a candidate loses
    float_rail: bool = False
    # round 7 (latch-side): when every verified candidate has severe text defects, the designer key compares severe
    # counts in steps of one device text above the pool minimum (the first step includes it), so the designer cost
    # decides between drawings with similar counts
    severe_steps: bool = False
    # round 7 (latch-side): a side-out stage is joined to its driver by name (split nets, each piece wired, one name)
    side_split: bool = False
    bias_names: bool = False          # round 7 (biasnames): in-netlist bias voltages drawn as two named wired pieces
    branch_cols: bool = False         # round 7 (branchcols): a stacked band block's branches over their series partners
    branch_rows: bool = False         # round 7 (branchrows): such a block right above (below) its partners when free
    glyphs: bool = False             # round 5: gate / amplifier glyphs for kept cells, switch glyphs for phase-gated MOS
    rungs: bool = False               # round 7 (rungs): a rung across the halves drawn in its own row, centred on the axis
    block_side: bool = False          # round 7 (rungs): a block-beside drawing's core oriented by the intent's port sides
    mirror_face: bool = False         # round 5 (review 2): a current mirror in one row is drawn as a facing pair
    bend_cap: int = 2
    # LLM components (§3.2): read by the ANCHOR arm only
    llm_dir: str = "llm"              # L2: 'llm' | 'zsrc'
    llm_pairs: str = "on"             # L3: 'on' | 'off'
    llm_tie: str = "llm"              # L4: 'llm' | 'zsrc'
    # misc
    use_names: bool = True            # C-raw (Z-src step 3, sinks by name); False under C-anon
    seed_block: int = 0
    production: bool = False          # opt-in bridge: r3 renderer and complete emitted-file verification
    tree_heuristic: str = "bbox"       # bounded engineering opt-in: exact tree L1 lower bound


# one flag per §3 row (WP-F N2S_ABL names): flag -> (field, value)
FLAGS = {
    "m3_flat": ("flat", True),                  # M2
    "m3_localrows": ("align_rows", "local"),    # M3
    "noorder": ("noorder", True),               # M4a
    "norailrow": ("norailrow", True),           # M4b
    "gate_side=none": ("gate_side", "none"),    # M5
    "bulk4": ("bulk4", True),                   # M6
    "nosym": ("sym", "off"),                    # M7
    "softsym": ("sym", "soft_all"),             # M7 redesign
    "onearr8": ("arrangements", False),         # M8
    "nozsslot": ("zs_slot", False),             # M9
    "moves_reassign": ("moves", "reassign"),    # M10
    "moves_bguard": ("moves", "bguard"),        # M10 redesign
    "rrr0": ("rrr_iters", 0),                   # M11
    "labels_reassign": ("labels", "reassign"),  # M12
    "labels_gfree_full": ("labels", "g_free_full"),  # M12 redesign
    "score=published": ("score", "published"),  # M13 (re-select)
    "rung0": ("rung0", True),                   # M14
    "notie": ("tie", "none"),                   # M15
    "tie_prelabel": ("tie", "pre"),             # M15 redesign
    "nodir": ("direction", False),              # M16
    "nodecorate": ("decorate", False),          # M17
    "satonly": ("decorate_band", False),        # M17 redesign
    "coaxial": ("coaxial", True),               # round 4 designer search
    "llm_dir=zsrc": ("llm_dir", "zsrc"),        # L2
    "llm_pairs=off": ("llm_pairs", "off"),      # L3
    "llm_tie=zsrc": ("llm_tie", "zsrc"),        # L4
}

ROW_FLAG = {"M2": "m3_flat", "M3": "m3_localrows", "M4a": "noorder", "M4b": "norailrow", "M5": "gate_side=none",
            "M6": "bulk4", "M7": "nosym", "M8": "onearr8", "M9": "nozsslot", "M10": "moves_reassign", "M11": "rrr0",
            "M12": "labels_reassign", "M13": "score=published", "M14": "rung0", "M15": "notie", "M16": "nodir",
            "M17": "nodecorate", "L2": "llm_dir=zsrc", "L3": "llm_pairs=off", "L4": "llm_tie=zsrc"}


def with_flags(cfg: ProbeConfig, flags) -> ProbeConfig:
    ch = {}
    for f in flags:
        f = f.strip()
        if not f:
            continue
        if f not in FLAGS:
            raise ValueError(f"unknown probe flag {f!r}")
        k, v = FLAGS[f]
        ch[k] = v
    return replace(cfg, **ch)


def diff(a: ProbeConfig, b: ProbeConfig) -> dict:
    return {f.name: (getattr(a, f.name), getattr(b, f.name)) for f in fields(ProbeConfig)
            if getattr(a, f.name) != getattr(b, f.name)}


def tier_of(n: int) -> str:
    return "S" if n <= 10 else "M" if n <= 25 else "L" if n <= 45 else "XL"


__all__ = ["TWIN_MIXES", "DEFAULT_TWIN_MIX", "BONUS_R2", "ProbeConfig", "FLAGS", "ROW_FLAG", "with_flags", "diff",
           "tier_of"]
