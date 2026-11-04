"""EDA input/output (round 3). ROUND3_PLAN.md §2.3 "EDA bundle", §3.3; I7 §4.3-4.8; I8 §4.7.

Modules
  names       emit_name / NameMap: per-format spellings and their map (pragmas, sidecars)      (WP-E)
  spice_out   write_spice with *n2s:map pragmas; parse(write_spice(c)) == c                   (WP-E)
  ltspice     read_asc (Value/Value2/SpiceLine, K, TEXT directives, IOPIN, ledger), write_asc (WP-E; write_asc is
              the I7 full fix and still raises NotImplementedError)
  xschem      .sch writer, bundle, stock/PDK/generated symbols, renetlist via xschem's own netlister, netgen L1 (WP-E)
  xschem_read reference reader of designer .sch files, two-way validation, wired_pin_share    (WP-I)
"""
