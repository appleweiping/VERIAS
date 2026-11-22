# Versions of the method's sessions, scored offline (runs/r8_probe_83eefe70, 90 pairs)

DF-X version 2 read back from each version's saved file; a role a pair lacks scores 0.

## Fixed policies and the method's picks (DF-X, mean over the pairs)

| policy | DF-X | crossings | bends | S_cross | S_bend | S_rel | S_orient |
|---|---|---|---|---|---|---|---|
| always A (the draft) | 0.676 | 0.478 | 12.922 | 0.626 | 0.604 | 0.708 | 0.728 |
| always B (engine realisation) | 0.690 | 0.911 | 17.400 | 0.512 | 0.544 | 0.693 | 0.716 |
| always B' (B, mirrored when the post-pass applies) | 0.697 | 1.067 | 18.133 | 0.492 | 0.543 | 0.692 | 0.716 |
| the loop's base (pre-loop learned selection) | 0.691 | 0.578 | 15.300 | 0.546 | 0.569 | 0.698 | 0.725 |
| the delivered version (method) | 0.691 | 0.700 | 15.878 | 0.544 | 0.552 | 0.694 | 0.726 |
| oracle over A and B' (bound, uses the reference) | 0.706 | | | | | | |
| oracle over every version (bound) | 0.710 | | | | | | |

## The look -> fix loop

- Pairs where the loop made at least one deliverable version: 53/90.
- DF-X of the loop's last version minus its base, over those pairs: mean 0.002; better 19, equal 20, worse 14.
- Crossings change 0.604, bends change 4.075 (last loop version minus base).

## Where the delivered version comes from

| source | pairs |
|---|---|
| A | 45 |
| B | 21 |
| B' | 7 |
| loop | 17 |
| other | 0 |

## Reference-free delivery rules between A and B' (offline; no loop)

| rule | DF-X | crossings | bends | S_cross | S_bend | S_rel | S_orient | pairs given A |
|---|---|---|---|---|---|---|---|---|
| always A | 0.676 | 0.478 | 12.922 | 0.626 | 0.604 | 0.708 | 0.728 | 90 |
| always B' | 0.697 | 1.067 | 18.133 | 0.492 | 0.543 | 0.692 | 0.716 | 0 |
| B' unless crossings > A + 1 | 0.694 | 0.567 | 16.111 | 0.533 | 0.541 | 0.693 | 0.721 | 16 |
| B' unless crossings > A | 0.691 | 0.389 | 14.822 | 0.594 | 0.571 | 0.695 | 0.726 | 32 |
| B' unless bends > 1.5 A + 2 | 0.692 | 0.656 | 11.789 | 0.542 | 0.588 | 0.695 | 0.725 | 37 |
| B' unless crossings > A or bends > 1.5 A + 2 (guard) | 0.691 | 0.389 | 12.689 | 0.594 | 0.586 | 0.697 | 0.730 | 51 |

## Look -> fix versions against their parent

| version kind | parent | n | DF-X change | better / worse DF-X | crossings change | bends change | readability better / same / worse / mixed |
|---|---|---|---|---|---|---|---|
| edit | A | 24 | +0.0068 | 11 / 3 | +0.08 | +3.79 | 4 / 8 / 11 / 1 |
| edit | B / B' | 1 | +0.0000 | 0 / 0 | +0.00 | -2.00 | 1 / 0 / 0 / 0 |
| edit | loop | 5 | +0.0001 | 2 / 1 | +0.00 | +0.60 | 2 / 0 / 3 / 0 |
| plan | B / B' | 28 | -0.0032 | 7 / 10 | +1.11 | +4.71 | 4 / 10 / 14 / 0 |
| plan | loop | 5 | +0.0099 | 1 / 2 | -0.20 | -1.60 | 2 / 3 / 0 / 0 |
