v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1150 250 1150 390 {}
N 1120 250 1150 250 {}
N 790 110 1120 110 {}
N 1120 110 1120 250 {}
N 1110 250 1120 250 {}
N 1150 390 1240 390 {}
N 1240 390 1240 480 {}
N 1240 480 1240 500 {}
N 1240 480 1400 480 {}
N 1400 480 1400 490 {}
N 1400 490 1400 500 {}
N 1120 390 1150 390 {}
N 1400 490 1430 490 {}
N 1430 490 1430 500 {}
N 1430 500 1480 500 {}
N 280 490 440 490 {}
N 280 490 280 500 {}
N 440 490 440 500 {}
N 280 390 280 490 {}
N 160 390 280 390 {}
N 440 390 440 490 {}
N 440 390 540 390 {}
N 540 110 730 110 {}
N 540 110 540 390 {}
N 540 390 560 390 {}
N 920 490 920 500 {}
N 760 490 920 490 {}
N 760 390 760 490 {}
N 640 390 760 390 {}
N 1020 250 1050 250 {}
N 1020 250 1020 390 {}
N 920 390 920 490 {}
N 920 390 1020 390 {}
N 760 490 760 500 {}
N 1020 390 1040 390 {}
N 40 390 80 390 {}
N 1400 560 1400 570 {}
N 1240 560 1240 570 {}
N 920 560 920 570 {}
N 760 560 760 570 {}
N 440 560 440 570 {}
N 280 560 280 570 {}
C {n2s_opin.sym} 1480 500 0 1 {name=n2s_p8 lab=Vo sim_pinnumber=1}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p7 lab=Vin sim_pinnumber=2}
C {n2s_cap_h.sym} 730 100 0 0 {name=C4 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1050 240 0 0 {name=C5 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_AMP1.sym} 80 360 0 0 {name=X3 format="@name @@p0 @@p1 AMP1"}
C {n2s_bb_AMP1.sym} 560 360 0 0 {name=X2 format="@name @@p0 @@p1 AMP1"}
C {n2s_bb_AMP1.sym} 1040 360 0 0 {name=X1 format="@name @@p0 @@p1 AMP1"}
C {n2s_res_v.sym} 270 500 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 500 0 0 {name=C3 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 750 500 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 910 500 0 0 {name=C2 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1230 500 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1390 500 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 280 570 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 440 570 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 760 570 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 920 570 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 1240 570 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 1400 570 0 0 {name=n2s_r6 lab=0}
C {n2s_note.sym} 2 622 0 0 {name=n2s_t9 txt="AMP1 (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 490 0 0 {name=n2s_n10 lab=net1}
C {n2s_lab.sym} 760 490 0 0 {name=n2s_n11 lab=net2}
