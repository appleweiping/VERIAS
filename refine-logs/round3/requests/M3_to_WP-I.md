# Request M3 -> WP-I (owner of `src/n2s/datasets.py`, `pdk.py`, `designer_metrics.py`, `eda/xschem_read.py`), 2026-10-14

METHOD_V3 §6.1 runs every C decision on the probe engine (`probe/m3`, branch `r3/M3`). Three WP-I deliverables gate
parts of it; the probe engine needs them in the following form (no change to any WP-I file is requested beyond what
the plan already assigns).

1. **PDK-to-primitive converter for NSX-dev cells (due 10-22; gates P0-T in T and NSX-dev-C in C).**
   The probe engine consumes an item dict per cell, exactly like the round-2 loaders:
   `{"id": <cell id, e.g. 'c_5b60e850a224'>, "circuit": n2s.netlist.Circuit, "ref_schematic": n2s.schematic.Schematic | None,
     "source": "nsx-dev", "pdk": "sg13g2" | "sky130" | ...}`
   where `circuit` holds only round-2 primitive kinds (`nmos`, `pmos`, `npn`, `pnp`, `res`, `cap`, `ind`, `diode`,
   `vsrc`, `isrc`, controlled sources) with round-2 pin roles (MOS `d g s b`), i.e. the `pdk.py` map applied to the
   xschem sim-mode netlist and written as primitive `M` lines (METHOD_V3 §6.1 "NSX-dev cells"). Device names must be the
   xschem instance names, so tau can map devices to the designer drawing. A cell whose conversion is not verified
   should be returned with `"ingest_verified": False` (the engine then leaves it out of C's panels, §4.4 readiness).
   A function such as `datasets.nsx_dev(converted=True) -> list[dict]` is enough; `probe/m3/data.by_id` will call it.
2. **MP gold (due 10-20).** Per circuit, the gold mirrored pairs as `set[frozenset[str]]` of device names:
   ALIGN-public `.const.json` symmetry pairs (ids mapped to IR device names) and designer-mirrored pairs from pin
   geometry for LTspice / P0 / NSX-dev-B drawings (`designer_metrics.mirror_pairs_from_pins`). The probe engine will
   compute MP F1 with the same `mirror_pairs_from_pins` on its own drawings, so the function must accept a round-2
   `Schematic` (pin coordinates from `Inst.pin_xy`).
3. **Automatic reference acceptance (§4.4, due 10-22).** A boolean per NSX-dev / LTspice reference drawing
   (`accepted`, plus the three sub-checks), so the D and MP panels of C can be frozen at 10-22 18:00.

Until (1) exists, iteration 0 and the F5 gate run without P0-T (stated in `refine-logs/round3/M3_ITER0.md`).
