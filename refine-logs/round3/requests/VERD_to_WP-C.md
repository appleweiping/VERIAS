# VER-D (WP-D) -> WP-C (owner of `binding.py`, `railspec.py`, `names.py`)

Branch `r3/VERD` provides the reader and `extract_drawn` that `binding.verify_file` consumes (I2 §4.4). What it does,
so the binding layer can rely on it (and where it waits on you):

1. **`extract.extract_drawn(sch, dialect=None, mode=None) -> DrawnCircuit`** with `nets: {id: DrawnNet}` (`names`
   case-folded visible names, `display` visible spellings, `glyphs` [(cell, role)], `textless_ground`,
   `textless_supply`, `wires`, `hidden` = n2s_net values, `hports`, `cells`, `source` in visible | ground | hidden |
   hport | synthetic), `devices: [DrawnDevice]` (`cell`, `name` = visible line 1 or None, `kind`, `text_lines`, `pins`
   (no `b` when an implied bulk is unresolved), `implied_bulk`, `shape_semantics` '' | 'implied_bulk' | 'lt3',
   `hidden` = the cell's n2s_* data, `model` from `name:cell`), `free_text`, `issues`, `mode` (n2s | foreign |
   legacy), `alias_cells` ({'ground': G, 'supply': S} from visible alias cells), `header`, `dialect`, `drawn_rails`
   ({named net: 'low' | 'high'} from glyph shapes), `ports` [(net, cell, n2s_dir)], `skipped`, `stats`.
2. **Text-less glyphs.** A text-less ground glyph is named `0` (or the `ground = G` of an alias cell); a text-less
   supply glyph is named only through a `supply = S` alias cell, else it carries no visible name (net named from
   n2s_net or synthetic, `textless_supply=True`). `TextlessSupplyGlyph` / `UnknownName` stay yours (they need the
   reference interface).
3. **Implied bulk.** `extract` calls `binding.implied_bulk(kind, drawn_rails)` and, while it raises
   NotImplementedError, uses the same rule locally (unique drawn rail of the polarity class, `drawn_rails` = NAMED nets
   with >= 1 rail glyph, class from the glyph shape gnd/vneg -> low, vdd -> high). Please keep the signature; nothing to
   change on my side when it lands. Unresolved -> `ImpliedBulkUnresolved` (error) and no `b` pin in n2s mode; foreign
   mode fills the round-2 way and reports a warning.
4. **Hidden data.** Reader and extractor emit `HiddenVisibleMismatch` (files with the provenance header) or
   `HiddenMismatchLegacy` (warning, round-2 files) for netlabel/port/rail `n2s_net`, device `n2s_name`, `n2s_bulk`,
   wire `n2s_net` vs the visible name of the net. `UntypedText` (warning) for every untyped text cell,
   `FreeTextNearWire` within 10 px of a wire, `sch.meta['ambiguous_annotations']` when such a note equals a net name.
5. **Foreign typing.** `read_drawio(mode='auto')` reads a file without any n2s marking in `foreign` mode: a text cell is a
   net label iff it is one token without `=` and its anchor touches a wire end or a pin (I2 §3.2), counted in
   `sch.meta['typed_by_rule']`. `binding.type_cells` can take `sch.meta['mode']` / `typed_by_rule` from there.
6. **Name folding.** Until `names.canon` lands, reader/extractor fold with `spice.numbers.CASE_SENSITIVE` (exact for
   spectre, lower case otherwise). Please tell me when `names.canon(name, dialect)` is implemented; I will switch
   `drawio._fold` / `extract._fold` to it (one-line change each).
