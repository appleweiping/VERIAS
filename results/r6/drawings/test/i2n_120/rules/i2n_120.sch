v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 280 110 {}
N 280 110 380 110 {}
N 380 110 400 110 {}
N 840 110 890 110 {}
N 840 60 840 110 {}
N 380 60 840 60 {}
N 380 60 380 110 {}
N 280 200 280 220 {}
N 280 110 280 200 {}
N 120 200 120 220 {}
N 120 200 280 200 {}
N 760 160 760 220 {}
N 920 140 920 220 {}
N 760 150 760 160 {}
N 760 150 810 150 {}
N 810 140 810 150 {}
N 810 140 920 140 {}
N 810 110 810 140 {}
N 800 110 810 110 {}
N 640 160 760 160 {}
N 640 110 640 160 {}
N 630 110 640 110 {}
N 960 110 990 110 {}
N 950 110 960 110 {}
N 920 140 960 140 {}
N 960 110 960 140 {}
N 560 110 570 110 {}
N 440 200 440 220 {}
N 440 200 600 200 {}
N 600 200 600 220 {}
N 560 110 560 140 {}
N 560 140 600 140 {}
N 600 140 600 200 {}
N 600 140 660 140 {}
N 660 110 660 140 {}
N 660 110 720 110 {}
N 480 110 560 110 {}
N 40 110 80 110 {}
N 920 280 920 290 {}
N 760 280 760 290 {}
N 600 280 600 290 {}
N 440 280 440 290 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
C {n2s_iopin.sym} 990 110 0 1 {name=n2s_p8 lab=Vo sim_pinnumber=1}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p7 lab=Vin sim_pinnumber=2}
C {n2s_bb_AMP1.sym} 80 80 0 0 {name=X3 format="@name @@p0 @@p1 AMP1"}
C {n2s_bb_AMP1.sym} 400 80 0 0 {name=X2 format="@name @@p0 @@p1 AMP1"}
C {n2s_cap_h.sym} 570 100 0 0 {name=C5 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_AMP1.sym} 720 80 0 0 {name=X1 format="@name @@p0 @@p1 AMP1"}
C {n2s_cap_h.sym} 890 100 0 0 {name=C4 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 220 0 0 {name=C3 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 220 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 220 0 0 {name=C2 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 750 220 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 220 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 120 290 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 280 290 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 440 290 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 600 290 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 760 290 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 920 290 0 0 {name=n2s_r6 lab=0}
C {n2s_note.sym} 2 342 0 0 {name=n2s_t9 txt="AMP1 (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 110 0 0 {name=n2s_n10 lab=net1}
C {n2s_lab.sym} 560 110 0 0 {name=n2s_n11 lab=net2}
