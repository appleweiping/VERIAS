* n2s round-5 generation input for cdb_lfa_telescopic_ota_fully_differential_sc_cmfb
* source: data/align_pairs/cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/2019_04_10_fully_differential_telescopic_OTA_single_devices_testbench.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: cell; the telescopic OTA DUT plus the bias source i5 (drawn); clock generator, SC-CMFB and sources removed
.global vdd!
.subckt DC_converter_2018_11_09_telescopic_ota_schematic vbiasnd vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp D1 vdd vss
m9 voutn vbiasn net8 0 nmos w=270e-9 l=20e-9 nfin=25
m8 voutp vbiasn net014 0 nmos w=270e-9 l=20e-9 nfin=25
m5 D1 D1 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 vbiasnd 0 0 nmos w=270e-9 l=20e-9 nfin=50
m3 net014 vinn net10 0 nmos w=270e-9 l=20e-9 nfin=70
m0 net8 vinp net10 0 nmos w=270e-9 l=20e-9 nfin=70
m7 voutp vbiasp1 net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m6 voutn vbiasp1 net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m2 net012 vbiasp2 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m1 net06 vbiasp2 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10


i5 vdd! D1 DC=40e-6
.ends DC_converter_2018_11_09_telescopic_ota_schematic
