v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 350 240 350 {}
N 100 340 100 350 {}
N 240 350 240 360 {}
N 240 260 240 350 {}
N 100 260 100 280 {}
N 180 180 180 230 {}
N 180 180 240 180 {}
N 180 230 200 230 {}
N 140 230 180 230 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 150 130 150 180 {}
N 100 180 150 180 {}
N 100 180 100 200 {}
N 100 160 100 180 {}
N 150 130 200 130 {}
N 140 130 150 130 {}
N 60 100 100 100 {}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 140 100 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 200 100 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_npn__t1.sym} 140 200 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 200 200 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @model"}
C {n2s_res_v__t1.sym} 90 280 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 230 360 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_vdd.sym} 240 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 240 420 0 0 {name=n2s_r3 lab=0}
C {n2s_lab.sym} 60 100 0 0 {name=n2s_n4 lab=VDD}
