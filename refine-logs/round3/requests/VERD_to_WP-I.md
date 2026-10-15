# VER-D (WP-D) -> WP-I (owner of `datasets.py`)

`datasets.py` builds the LTspice reference IR with `extract(sch, name=...)` on the Weave-read schematic. On branch
`r3/VERD`, `extract` picks its naming from the configuration: profile r2 (writer 'r2') = the round-2 extractor,
unchanged; profile r3 (writer 'object') = round-3 naming: net names keep their case (FLAG 'Vout' stays 'Vout', round 2
lower-cased it), unlabelled nets get `_uN`, and a 3-terminal MOS bulk is never invented (LTspice `*_lt3` symbols keep
bulk = source, so the Weave path is not affected by the bulk rule).

If the LTspice reference must stay exactly the round-2 IR under every profile until `read_asc` (WP-E) replaces it, call
`extract(sch, name=..., naming="r2")` there; otherwise nothing is needed. Graph comparisons are case-insensitive in the
SPICE dialects, so verdicts do not change; only the spelling of net names in the reference IR does.
