* n2s round-6 generation input for a2019_telescopic_ota_virtuoso
* source: data/align_pairs/a2019_telescopic_ota_virtuoso/netlist (2019-01-ALIGN 931263c, BSD-3-Clause)
* recipe: cell; the OTA subckt of the testcase netlist (the testbench around it is not drawn); vdd! global, node 0 ground; the bias current I3 = idc (a testbench .PARAM, kept as written)
.global vdd!
.subckt cascode_current_mirror_ota vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp
m10 voutn vbiasn net10 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m4 net1 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m3 net6 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m2 voutp vbiasn net11 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m1 net10 vinp net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m0 net11 vinn net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m9 net13 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
m8 net12 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
m7 voutn vbiasp1 net13 net13 pmos_rvt w=135e-9 l=20e-9 nfin=5
m6 voutp vbiasp1 net12 net12 pmos_rvt w=135e-9 l=20e-9 nfin=5
i3 vdd! net1 DC=idc
.ends cascode_current_mirror_ota
