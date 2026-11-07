* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_hard_892 VDD VSS VB1 VB2
R60 net25 VSS resistor
R57 net16 VSS resistor
R58 VDD net29 resistor
R54 VDD net30 resistor
R50 VDD net28 resistor
R47 VDD net31 resistor
Q51 VSS net15 net7 0 pnp
Q55 VSS net16 VB1 0 pnp
Q48 net15 net16 net27 0 pnp
Q54 VB1 VB1 net30 0 pnp
Q58 net14 VB1 net29 0 pnp
Q50 net7 VB1 net28 0 pnp
Q47 net27 VB1 net31 0 pnp
Q60 net26 VB2 net25 0 npn
Q57 net16 VB2 VSS 0 npn
Q53 VB2 VB2 VSS 0 npn
Q49 net15 VB2 VSS 0 npn
Q59 net14 net7 net26 0 npn
Q52 VDD net7 VB2 0 npn
Q56 VDD net14 net16 0 npn
C49 net15 VSS capacitor
C58 VDD net14 capacitor
.ends amsb_hard_892
.end
