# Explicit hierarchy prototype

This prototype preserves source cell definitions and instance relationships. It is separate from the frozen flat ALIGN/DeepSeek benchmark and makes no LLM calls.

| Saved example | Scope | Actual drawing verification |
| --- | --- | --- |
| [Small repeated hierarchy](small/hierarchy.drawio) | 3 definitions, 4 child instances, 5 pages, 4 flattened resistors | All 5 pages and the reconstructed output pass. Two leaf pages pass visibility; 3 attribute-free macro pages are N/A. |
| [ALIGN VCO](vco/hierarchy.drawio) | 4 definitions, 26 child instances, 27 pages, 144 flattened MOS devices, 27 ordered top ports | 24 leaf pages pass. The top page and two VCO macro pages fail routing/binding. The whole drawing is **not verified**. |

Each directory contains the exact input, linked editable drawing, page manifest, verification report and actual draw.io PNG previews. The VCO failure is retained in [verification.json](vco/verification.json); this is a structural/scale example, not a completed 27-page schematic. Source: ALIGN-public `examples/vco_dtype_12_hierarchical/vco_dtype_12_hierarchical.sp`.

The small [top preview](small/top.png) and [leaf preview](small/leaf.png) were exported with draw.io 31.7.0. Click a child symbol in the editable document to open its instance page; child pages also have a return link.

## Interface

```python
from n2s.design_hierarchy import parse_design, flatten_view, verify_view
from n2s.hierarchy_render import render_hierarchy, verify_hierarchy_drawio

design = parse_design(text, "top", top="top", dialect="hspice")
view = design.view((), depth=0)  # keep immediate children as named-port symbols
expanded = view.expand(("Xleft",))
assert verify_view(expanded).verified

bundle = render_hierarchy(design, time_limit=1.0, max_pages=64)
# bulk_rule="bulk4" exposes every MOS terminal for a native backend.
document = bundle.write("work/hierarchy")
report = verify_hierarchy_drawio(design, document.read_text())
assert report["verified"]
```

`design.definitions` stores each original cell once. `design.instances` maps full tuple paths to ordered ports, actual port bindings, raw overrides and effective parameter scopes. Local nets in repeated instances stay separate, including local names such as VDD/VSS unless explicitly global.

`bundle.pages[key]` contains `circuit`, `schematic`, `instance_path`, `cell_name`, `child_pages` (device name to page key), and the local certificate. Geometry is cached by cell and effective parameter environment, while instance pages and links remain distinct. A native exporter can consume these Circuit/Schematic pairs without reconstructing placement from an image.

The saved-document contract checks the complete page set, ordered interfaces, actual symbol pin roles, child links, and each local electrical certificate. It then extracts the **saved geometry**, joins leaf circuits through the actual parent pin bindings, and compares that composed circuit with the source flattening. Source-only `verify_view` is a separate controlled-expansion check. Parent definitions marked `drawn` are represented on their required child pages; an individual macro page is not a complete standalone implementation.

## Reproduction

From the repository root, with the project Python environment:

```sh
PYTHONPATH=src N2S_PROFILE=r3 python scripts/render_design_hierarchy.py \
  results/round3_hierarchy/small/source.sp --top top --dialect hspice \
  --out work/hierarchy-small --time-limit 1

PYTHONPATH=src N2S_PROFILE=r3 python -m pytest -q \
  tests/round3/test_explicit_hierarchy.py tests/round3/test_hierarchy_render.py
```

The final targeted suite passed **12 tests**. It covers multiple levels, repeated/local names, defaults and overrides, inherited multiplicity, bus names, saved output composition, wrong links, exchanged parameterized pages, missing pages, port-order edits and parameter edits. VCO source-scope audits also pass; the retained drawing report records its routing limit.

This is a bounded prototype. It does not guarantee routing every macro page, implement interactive collapse/expand editing, or claim native parameterized cell reuse. Native packages currently materialize instance-specific cells; reusing one parameterized master across different overrides and validating it in the target PDK remain separate work.
