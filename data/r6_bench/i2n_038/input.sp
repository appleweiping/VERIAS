* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_038 latch2 vdd! vout_p vout_m latch1 latch3 vinn vinp vrefn vrefp
M1 net2 latch2 vdd! vdd! pmos
M2 vout_p latch2 vdd! vdd! pmos
M3 vout_p vout_m vdd! vdd! pmos
M4 vout_m vout_p vdd! vdd! pmos
M5 vout_m latch1 vdd! vdd! pmos
M6 net1 latch1 vdd! vdd! pmos
M7 net4 latch3 0 0 nmos
M8 net2 vinn net4 net4 nmos
M9 net1 vinp net4 net4 nmos
M10 net1 vrefn net4 net4 nmos
M11 net2 vrefp net4 net4 nmos
M12 vout_p vout_m net2 net2 nmos
M13 vout_m vout_p net1 net1 nmos
.ends i2n_038
.end
