v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 480 340 480 380 {}
N 420 340 480 340 {}
N 480 240 480 340 {}
N 120 240 120 340 {}
N 120 340 180 340 {}
N 120 340 120 380 {}
N 300 210 360 210 {}
N 240 210 300 210 {}
N 300 140 300 210 {}
N 300 340 360 340 {}
N 240 340 300 340 {}
N 120 140 120 180 {}
N 480 140 480 180 {}
N 420 210 440 210 {}
N 160 210 180 210 {}
N 480 440 480 450 {}
N 120 440 120 450 {}
N 300 270 300 280 {}
N 480 70 480 80 {}
N 300 70 300 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 450 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ind_v__t1.sym} 110 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 290 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 490 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 160 180 0 1 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_ind_h__t1.sym} 240 200 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 420 200 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 440 180 0 0 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_cap_h__t1.sym} 240 330 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 290 280 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 360 330 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 110 380 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 490 380 0 1 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 300 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 480 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 300 270 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 480 450 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 120 340 0 0 {name=n2s_n7 lab=net3}
C {n2s_lab_below.sym} 300 350 0 0 {name=n2s_n8 lab=net4}
C {n2s_lab.sym} 300 210 0 0 {name=n2s_n9 lab=net5}
C {n2s_lab.sym} 480 340 0 0 {name=n2s_n10 lab=net6}
C {n2s_note_net.sym} 485 156 0 0 {name=n2s_t11 txt=net13}
C {n2s_note_net.sym} 125 156 0 0 {name=n2s_t12 txt=net14}
