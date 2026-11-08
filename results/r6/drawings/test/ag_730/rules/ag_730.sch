v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 450 110 {}
N 450 110 450 1110 {}
N 420 1100 420 1110 {}
N 420 1110 450 1110 {}
N 420 1340 420 1520 {}
N 420 1340 480 1340 {}
N 480 1110 480 1340 {}
N 450 1110 480 1110 {}
N 160 560 160 590 {}
N 160 350 160 560 {}
N 150 350 160 350 {}
N 160 590 160 790 {}
N 120 790 160 790 {}
N 120 790 120 800 {}
N 150 590 160 590 {}
N 50 560 160 560 {}
N 50 560 50 1550 {}
N 50 1550 380 1550 {}
N 70 590 90 590 {}
N 70 590 70 1310 {}
N 70 1310 80 1310 {}
N 450 1310 460 1310 {}
N 460 1310 460 1590 {}
N 420 1590 460 1590 {}
N 420 1580 420 1590 {}
N 420 1590 420 1760 {}
N 120 1140 120 1280 {}
N 120 1100 120 1140 {}
N 120 1140 170 1140 {}
N 170 1070 170 1140 {}
N 170 1070 380 1070 {}
N 160 1070 170 1070 {}
N 230 1310 390 1310 {}
N 230 1310 230 1350 {}
N 120 1350 230 1350 {}
N 120 1340 120 1350 {}
N 120 140 120 150 {}
N 80 150 120 150 {}
N 80 150 80 250 {}
N 80 250 90 250 {}
N 80 250 80 350 {}
N 80 350 90 350 {}
N 420 1820 420 1830 {}
N 120 860 120 870 {}
N 420 1030 420 1040 {}
N 120 1030 120 1040 {}
N 120 70 120 80 {}
N 400 1580 400 1590 {}
N 100 1340 100 1350 {}
N 400 1100 400 1110 {}
N 140 1100 140 1110 {}
N 140 140 140 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 870 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 160 160 0 1 {name=p11 lab=VOUT1 sim_pinnumber=3}
C {n2s_npn4.sym} 160 80 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 580 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 800 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 1040 0 1 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 380 1040 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 80 1280 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 390 1300 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 380 1520 0 0 {name=Q4 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 1760 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=r5 lab=0}
C {n2s_vdd.sym} 120 1030 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 140 1110 0 0 {name=r7 lab=0}
C {n2s_vdd.sym} 420 1030 0 0 {name=r8 lab=VDD}
C {n2s_gnd.sym} 400 1110 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 100 1350 0 0 {name=r10 lab=0}
C {n2s_gnd.sym} 400 1590 0 0 {name=r11 lab=0}
C {n2s_gnd_named.sym} 420 1830 0 0 {name=r12 lab=VSS}
C {n2s_lab.sym} 90 250 0 0 {name=n12 lab=VOUT1}
