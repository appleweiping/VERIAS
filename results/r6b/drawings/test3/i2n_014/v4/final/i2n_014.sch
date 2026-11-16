v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 340 120 350 {}
N 120 350 280 350 {}
N 280 350 280 380 {}
N 280 240 280 350 {}
N 230 210 240 210 {}
N 160 210 230 210 {}
N 230 160 230 210 {}
N 230 160 280 160 {}
N 280 140 280 160 {}
N 280 160 280 180 {}
N 160 110 170 110 {}
N 170 110 240 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 140 120 160 {}
N 120 160 120 180 {}
N 120 240 120 280 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 280 440 280 450 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_npn__t1.sym} 160 180 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 240 180 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @model"}
C {n2s_res_v__t1.sym} 110 280 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 270 380 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 280 450 0 0 {name=n2s_r3 lab=0}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n4 lab=net1}
C {n2s_lab.sym} 230 210 0 1 {name=n2s_n5 lab=net3}
C {n2s_lab.sym} 280 350 0 0 {name=n2s_n6 lab=net4}
C {n2s_note_net.sym} 125 256 0 0 {name=n2s_t7 txt=net5}
