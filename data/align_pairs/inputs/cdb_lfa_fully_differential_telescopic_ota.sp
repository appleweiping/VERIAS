* n2s round-5 generation input for cdb_lfa_fully_differential_telescopic_ota
* source: data/align_pairs/cdb_lfa_fully_differential_telescopic_ota/Netlist (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: cell; the DUT subcircuit only (deck also carries .PSS/.TRAN analyses)
.global vdd!
.subckt DC_converter_2018_11_09_telescopic_ota_schematic vbiasnd vinn vinp voutn voutp D1

m9 voutn vbiasn net8 0 nmos w=270e-9 l=20e-9 nfin=25
m8 voutp vbiasn net014 0 nmos w=270e-9 l=20e-9 nfin=25
m5 D1 D1 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 vbiasnd 0 0 nmos w=270e-9 l=20e-9 nfin=50
m3 net014 vinn net10 0 nmos w=270e-9 l=20e-9 nfin=70
m0 net8 vinp net10 0 nmos w=270e-9 l=20e-9 nfin=70
m7 voutp vbiasp net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m6 voutn vbiasp net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m2 net012 vbiasp1 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m1 net06 vbiasp1 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
c2 voutp 0 60e-15
c3 voutn 0 60e-15
.ends DC_converter_2018_11_09_telescopic_ota_schematic
