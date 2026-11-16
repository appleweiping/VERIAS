# Delivered editable drawings (round 6b)

Every file here is the delivered drawing of one circuit as saved by xschem: `<cell>.sch` with its symbols (`*.sym`),
`xschemrc` (open with `cd <folder> && xschem <cell>.sch`), the netlist xschem exported from the saved file
(`xschem_netlist.spice`, the one checked name-bound + Netgen against the input), the plan and the version record.
Hierarchical designs keep one folder per cell under `cells/<cell>/final/`.

* `test3/<pair>/v4/` - ours (method v4, frozen d46757d), the final test split; `test3/<pair>/direct_loop/` - the
  strongest external baseline (the model scripting the editor itself with the same check-and-fix loop).
* `test2_validation/<pair>/v4/` - ours on the validation split.

Pictures of every drawing (with the official drawing next to it) are in `results/r6b/deck/*.pptx`.
