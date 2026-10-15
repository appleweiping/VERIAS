# EDA (WP-E) -> WP-C (owner of `src/n2s/binding.py`, `src/n2s/railspec.py`, `src/n2s/names.py`)

`reverify` (branch `r3/EDA`) takes its verdict from `binding.verify_file` as soon as that stops raising
`NotImplementedError`, and uses a name-pinned fallback until then (`Report.lint['verify_path']` says which). Please
confirm or correct the call it makes:

```python
from n2s import binding
v = binding.verify_file(source_circuit, drawio_text)   # -> verdict.Verdict
verified_part = v.verified                              # reverify adds its own errors (lint, S==D, refs, attributes)
reverify_issues += v.issues                             # verdict.Issue records, merged without duplicates
```

Notes from the fallback that may matter for your implementation:
- devices are bound by the VISIBLE line-1 name of the device label; identity attributes (`n2s_name`, cell ids) are
  used only for the typed diff and for references, never for the verdict;
- untyped text cells are removed before extraction (never a name, never connected) and give `FreeTextNearWire`;
- the attribute part (A) is checked by reverify itself with `semantics.signature` per bound pair (`AttrMismatch` with
  `model a -> b; key a -> b` in `detail`), so a `verify_file` that covers T/B/P only is enough for reverify.
- For the xschem path (`.sch`), reverify re-netlists with xschem and compares circuits; a circuit-vs-circuit entry
  point (`binding.verify(reference, renetlisted, labels=...)`) would let both paths use your binding.
