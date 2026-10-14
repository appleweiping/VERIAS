"""EDA input/output (round 3). ROUND3_PLAN.md §2.3 "EDA bundle", §3.3; I7 §4.3-4.8; I8 §4.7.

Modules
  names       emit_name / NameMap: per-format spellings and their map (pragmas, sidecars)      (WP-E)
  spice_out   write_spice with *n2s:map pragmas; parse(write_spice(c)) == c                   (WP-E)
  ltspice     read_asc (Value/Value2/SpiceLine, K, TEXT directives, IOPIN, ledger), write_asc (WP-E)
  xschem      .sch writer, bundle, generated symbols, renetlist via xschem's own netlister    (WP-E)
  xschem_read reference reader of designer .sch files, two-way validation, wired_pin_share    (WP-I)

WP0 skeleton: every function raises NotImplementedError until its owner lands it.
"""
