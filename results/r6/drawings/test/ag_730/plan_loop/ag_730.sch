v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 660 350 680 350 {}
N 450 350 660 350 {}
N 1320 420 1320 560 {}
N 1350 350 1360 350 {}
N 1360 350 1360 420 {}
N 1320 420 1360 420 {}
N 660 350 660 420 {}
N 660 420 1320 420 {}
N 720 590 720 800 {}
N 720 380 720 590 {}
N 150 590 720 590 {}
N 760 110 1280 110 {}
N 760 110 760 150 {}
N 720 150 760 150 {}
N 720 150 720 320 {}
N 720 140 720 150 {}
N 120 140 120 180 {}
N 120 180 170 180 {}
N 170 110 170 180 {}
N 160 110 170 110 {}
N 170 110 680 110 {}
N 120 180 120 320 {}
N 1320 140 1320 150 {}
N 1320 150 1330 150 {}
N 1280 350 1290 350 {}
N 1280 190 1280 350 {}
N 1280 190 1330 190 {}
N 1330 150 1330 190 {}
N 1330 150 1340 150 {}
N 1340 140 1340 150 {}
N 1340 140 1400 140 {}
N 80 590 90 590 {}
N 80 390 80 590 {}
N 80 390 120 390 {}
N 120 380 120 390 {}
N 160 350 390 350 {}
N 720 860 720 870 {}
N 1320 620 1320 630 {}
N 1320 70 1320 80 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 700 380 700 390 {}
N 140 380 140 390 {}
N 1300 140 1300 150 {}
N 700 140 700 150 {}
N 140 140 140 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1320 630 0 0 {name=p9 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 1400 140 0 1 {name=p11 lab=VOUT1 sim_pinnumber=3}
C {n2s_pnp4.sym} 160 80 0 1 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 680 80 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1280 80 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 320 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 390 340 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 320 0 0 {name=Q4 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1290 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 580 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 560 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 800 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=r5 lab=0}
C {n2s_vdd.sym} 720 70 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 700 150 0 0 {name=r7 lab=0}
C {n2s_vdd.sym} 1320 70 0 0 {name=r8 lab=VDD}
C {n2s_gnd.sym} 1300 150 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 140 390 0 0 {name=r10 lab=0}
C {n2s_gnd.sym} 700 390 0 0 {name=r11 lab=0}
C {n2s_gnd_named.sym} 720 870 0 0 {name=r12 lab=VSS}
