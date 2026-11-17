* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_511 VSS VOUT1 VOUT2 VLO1 VLO2 VBB1 VBB2
M6 VOUT1 VLO1 VBB2 VSS nmos4
M7 VOUT1 VLO2 VBB1 VSS nmos4
M8 VOUT2 VLO1 VBB1 VSS nmos4
M9 VOUT2 VLO2 VBB2 VSS nmos4
.ends ag_511
.end
