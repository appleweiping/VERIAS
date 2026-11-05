# Independent A105 synthetic development transfer control

Prepared by the fresh reviewer from source topology on 2026-11-04. No parser,
topology preflight, placement solver, router, renderer or simulation was run
before freezing this source and its expectations. The producer executor must
not see this source before its implementation is frozen.

The whole-deck SPICE source has neutral internal node and instance names. Its
three core regions retain the demonstrated mirror-fed latch and differential
decision/CMOS terminal stage. The bias/reference is a separately current-fed,
resistor-degenerated diode NMOS, adding a passive and independent source and
changing the source node of the reference device. This is a source-authored
topology change beyond renaming. The supplied generic model cards make no
original-technology or numerical-validation claim.

Expected memberships are semantic source regions; actual source-derived stage
IDs must be observed after the patch freezes. A different legitimate grouping
or a declined inference remains evidence and is not permission to revise the
source after observing a render. The predeclared core order is driver, latch,
terminal stage from left to right with adjacent vertical extent overlap and
only n131/n132 split at the terminal-stage boundary.

Use one first compiled-intent candidate. Keep actual saved/native evidence,
declared-versus-observed boundary distinctions and every failure. This is a
small synthetic development transfer control, not a new blinded experiment.
