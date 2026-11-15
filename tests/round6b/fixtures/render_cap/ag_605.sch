v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 110 180 110 {}
N 50 70 120 70 {}
N 170 70 170 110 {}
N 120 70 170 70 {}
N 120 70 120 80 {}
N 160 110 170 110 {}
N 220 70 290 70 {}
N 220 70 220 80 {}
N 120 140 120 180 {}
N 220 140 220 180 {}
N 220 240 220 250 {}
N 120 240 120 250 {}
C {n2s_gnd_named_pin.sym} 120 250 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 290 70 0 1 {name=n2s_p4 lab=IOUT1 sim_pinnumber=2}
C {n2s_ipin.sym} 50 70 0 0 {name=n2s_p3 lab=IB1 sim_pinnumber=3}
C {n2s_npn__t1.sym} 160 80 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 180 80 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 110 180 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 230 180 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 220 250 0 0 {name=n2s_r2 lab=VSS}
C {n2s_note_net.sym} 225 156 0 0 {name=n2s_t5 txt=net3}
C {n2s_note_net.sym} 125 156 0 0 {name=n2s_t6 txt=net7}
