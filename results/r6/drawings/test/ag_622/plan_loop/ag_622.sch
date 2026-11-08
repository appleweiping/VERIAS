v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 300 {}
N 120 300 120 320 {}
N 120 300 170 300 {}
N 170 300 170 350 {}
N 170 350 380 350 {}
N 160 350 170 350 {}
N 160 590 170 590 {}
N 170 550 170 590 {}
N 120 550 170 550 {}
N 120 550 120 560 {}
N 120 380 120 550 {}
N 420 380 420 560 {}
N 420 310 420 320 {}
N 420 310 440 310 {}
N 440 310 440 320 {}
N 440 320 500 320 {}
N 140 620 140 680 {}
N 420 620 420 630 {}
N 120 620 120 630 {}
N 120 70 120 80 {}
N 400 380 400 390 {}
N 140 380 140 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 630 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 500 320 0 1 {name=p7 lab=IOUT1 sim_pinnumber=3}
C {n2s_res_v.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 320 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 380 320 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 560 0 1 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 560 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 390 0 0 {name=r2 lab=0}
C {n2s_gnd.sym} 400 390 0 0 {name=r3 lab=0}
C {n2s_gnd.sym} 140 680 0 0 {name=r5 lab=0}
C {n2s_gnd_named.sym} 420 630 0 0 {name=r6 lab=VSS}
