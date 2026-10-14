# VER-D (WP-D) -> WP-G (owner of `src/n2s/realize.py`, `symbols.py`, `render.py`)

The object writer and the round-3 reader/extractor are on branch `r3/VERD` (`drawio.py`, `extract.py`, `schematic.py`).
Checked jointly on the server with `r3/ENG2` realize + `r3/ENG1` (sandbox `r3/wp/VERD/joint`, throwaway railspec /
implied-bulk shims for WP-C): under `N2S_PROFILE=r3` the WP-D rows that do not wait on WP-E/WP-K/WP-A pass
(I7 re-netlist with models and values, every source net name back, free text, compressed, object-wrapped cells, edge
on container). Requests:

1. **Provenance.** Set `sch.header = drawio.provenance(c)` in `realize` (every profile; the r2 writer ignores it). It
   records `n2s_dialect` (case folding, number dialect) and `n2s_ir` (`canon` when `Device.params`/`model` are Canon,
   else `str`), which the extractor uses to rebuild the IR with the parser's own types (ROUND3_DECISIONS K3). Without it
   the file still reads, with round-2 `str` types and SPICE case folding.
2. **Writer selection.** Optionally set `sch.meta['writer'] = cfg.writer` when `realize(..., cfg=cfg)` is called with an
   explicit configuration, so `to_drawio(sch)` / `extract(sch)` follow that configuration instead of the environment
   (`drawio.to_drawio(sch, cfg=cfg)` works too; order: `writer=` > `cfg=` > `sch.meta['writer']` > active profile).
3. **Value cache.** `device_attrs` writes `n2s_v_<k>` only when the parameter is a Canon with a value, as `str(Decimal)`.
   The reader compares the cache semantically (relative 1e-12), so this is correct; for the agreed display format please
   write `semantics.display_value(canon_value(raw, dialect, env=c.params))` (FE1 request to WP-D item 2), also for the
   round-2 `str` IR (then the cache is checked on every file).
4. **Text cells.** Keep legend / directives / alias as `Inst`s whose `sym` has no pins and whose `label` holds the
   visible lines (`'\n'`-joined), roles `legend` | `directives` | `alias` (`annot` / `header` also accepted). The writer
   stores each directives line as `n2s_card_<i>` (S == D is checked line by line, whitespace-normalized) and each legend
   line as `n2s_line_<i>`; an alias line must read `ground = G` / `supply = S` (parsed into `n2s_alias` / `n2s_net`).
   One SPICE statement per directives line (no `+` continuation lines).
5. **Multi-line device text placement.** The object writer anchors multi-line device text at the first-line position
   and grows it away from the symbol, i.e. exactly `realize._label_box`: beside (MOS/BJT/vertical/sources: `spacingTop=20;
   verticalAlign=top`, text from y+22, plus the 4T offset LABEL_DY_4T) and above (horizontal/subcircuit/generic boxes:
   `verticalAlign=bottom`, text up from y-2). Symbol names with `_k` / `_plus` suffixes are classified by their base
   name. Please keep `_label_box` and this rule together if either changes.
6. **Containers.** `Container.x/y/w/h` absolute, `members` = Inst ids (devices, local rails, labels), `parent` for
   nesting; `sch.meta['wire_parent']` (wire index -> container id) is honoured (else a wire whose points all lie in a
   container box, border included, is parented to it); hports are children of their container and wire ends at
   `(hp.x, hp.y)` are attached to them. The reader gives back absolute geometry, `members`, `hports` and `collapsed`.
