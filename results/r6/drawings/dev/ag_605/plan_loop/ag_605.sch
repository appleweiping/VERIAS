v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 170 110 {}
N 170 110 240 110 {}
N 50 80 110 80 {}
N 110 70 110 80 {}
N 110 70 120 70 {}
N 120 70 120 80 {}
N 170 60 170 110 {}
N 120 60 170 60 {}
N 120 60 120 70 {}
N 120 140 120 220 {}
N 280 140 280 220 {}
N 280 70 280 80 {}
N 280 70 300 70 {}
N 300 70 300 80 {}
N 300 80 360 80 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
N 260 140 260 150 {}
N 140 140 140 150 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 360 80 0 1 {name=n2s_p6 lab=IOUT1 sim_pinnumber=2}
C {n2s_ipin.sym} 50 80 0 0 {name=n2s_p5 lab=IB1 sim_pinnumber=3}
C {n2s_npn4.sym} 160 80 0 1 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 240 80 0 0 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 290 220 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 260 150 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd_named.sym} 280 290 0 0 {name=n2s_r4 lab=VSS}
C {n2s_note_net.sym} 285 176 0 0 {name=n2s_t7 txt=net3}
C {n2s_note_net.sym} 125 176 0 0 {name=n2s_t8 txt=net7}
