v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 360 220 390 {}
N 320 340 320 360 {}
N 220 360 320 360 {}
N 120 340 120 360 {}
N 120 360 220 360 {}
N 320 150 320 180 {}
N 320 140 320 150 {}
N 320 150 400 150 {}
N 120 150 120 180 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 120 240 120 280 {}
N 320 240 320 280 {}
N 360 210 400 210 {}
N 40 210 80 210 {}
N 220 450 220 460 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
C {n2s_gnd_named_pin.sym} 220 460 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=2}
C {n2s_ipin.sym} 400 210 0 1 {name=n2s_p5 lab=VIN2 sim_pinnumber=3}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_opin.sym} 400 150 0 1 {name=n2s_p7 lab=VOUT2 sim_pinnumber=5}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 330 80 0 1 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 80 180 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 360 180 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 110 280 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 330 280 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 210 390 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 120 70 0 0 {name=n2s_r1 lab=VDD}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_note_net.sym} 159 347 0 0 {name=n2s_t8 txt=net1}
C {n2s_note_net.sym} 325 256 0 0 {name=n2s_t9 txt=net7}
C {n2s_note_net.sym} 125 256 0 0 {name=n2s_t10 txt=net8}
