* n2s round-5 generation input for cdb_lfa_cascode_current_mirror_ota
* source: data/align_pairs/cdb_lfa_cascode_current_mirror_ota/cascode_current_mirror_ota.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: strip; testbench sources and load removed (drawing shows none of them); their nets become ports
.global vdd!
.subckt cascode_current_mirror_ota vinn vinp voutp net17 vbiasn vbiasp
m25 voutp vbiasn net034 0 nmos w=27e-9 l=20e-9 nfin=24
m24 vbiasnd vbiasn net033 0 nmos w=27e-9 l=20e-9 nfin=24
m17 net16 vinn net24 0 nmos w=27e-9 l=20e-9 nfin=30
m16 net24 net17 0 0 nmos w=27e-9 l=20e-9 nfin=15
m15 net27 vinp net24 0 nmos w=27e-9 l=20e-9 nfin=30
m14 net17 net17 0 0 nmos w=27e-9 l=20e-9 nfin=15
m11 net033 vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=30
m10 net034 vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=30
m1nup vbiasn vbiasn net9b 0 nmos w=270e-9 l=20e-9 nfin=3
m1ndown net9b net9b 0 0 nmos w=270e-9 l=20e-9 nfin=5
m1pup net8b net8b vdd! vdd! pmos w=270e-9 l=20e-9 nfin=5
m1pdown vbiasp vbiasp net8b net8b pmos w=270e-9 l=20e-9 nfin=5
m27 net27 vbiasp net021 net021 pmos w=27e-9 l=20e-9 nfin=60
m26 net16 vbiasp net015 net015 pmos w=27e-9 l=20e-9 nfin=60
m23 voutp vbiasp net024 net024 pmos w=27e-9 l=20e-9 nfin=120
m22 vbiasnd vbiasp net06 net06 pmos w=27e-9 l=20e-9 nfin=120
m21 net015 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=5
m20 net06 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=10
m19 net021 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=5
m18 net024 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=10
.ends cascode_current_mirror_ota
