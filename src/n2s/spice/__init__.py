"""Strict SPICE front end (round 3; WP-A, numbers by WP-B). ROUND3_PLAN.md §2.1-§2.2, I7 §4.2, I1 §4.3.

Modules
  lexer    physical lines, comments, continuations, blocks, title policy, tokenizer      (WP-A)
  grammar  supported subset per element letter, token roles, directive classes         (WP-A)
  params   whitelisted parameter evaluator, scope precedence, flatten binding           (WP-A)
  ledger   Token / Statement / Ledger records and the front-end errors                  (WP-A)
  numbers  per-dialect number scale tables, exact Decimal values, exact display         (WP-B)

WP0 skeleton: data records are defined; every function raises NotImplementedError until its owner lands it.
"""
