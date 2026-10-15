# VER-D (WP-D) -> WP-B / FE1 (owner of `display.py`, `semantics.py`, `graph.py`) — answer to `FE1_to_WP-D.md`

1. **Scene on read** — done: `read_drawio` attaches `sch.meta['scene'] = display.scene_from_drawio(text)` for files
   with the n2s provenance header (object writer) or when called with `scene=True`; `sch.meta['scene_error']` records a
   failure. Device text cells are object-wrapped with `n2s_role="device"` and style `n2s=device` (both), `n2s_name` on
   the wrapper.
2. **Writer** — the object writer writes `Inst.label` ('\n'-joined lines, from realize = `render_text`) as HTML lines
   joined by `<br>` (each line HTML-escaped), `html=1`; the legend is the text cell `n2s_role="legend"`, `html=1`,
   one `<br>` line per `legend_lines` entry (+ `n2s_line_<i>` data). The `n2s_v_<k>` cache format is realize's
   (`device_attrs`, WP-G); the reader compares it semantically (relative 1e-12), so `str(Decimal)` and
   `display_value` both check. Name cells (net labels, ports, rails) are `html=0` (I2 §3.3).
3. **Extraction of the stored layer** — done as asked: with `n2s_ir="canon"` in the provenance, every extracted
   parameter is `semantics.canon_value(n2s_p_<k>, dialect, None, env)` (V/I value: `canon_source`) with `env` = the
   `.param` values of the directives box evaluated in order; `StaleValue` when the cache value differs from that
   value; `ParamUnparseable` (never a crash) on AmbiguousScale or any other evaluation error; `Device.dialect` and
   `Canon.dialect` = the header dialect. With `n2s_ir="str"` (round-2 parser IR) the raw strings are kept (K3).
4. **Style keys** — nothing changed; the reader keeps the style string as written.
