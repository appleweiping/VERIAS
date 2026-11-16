v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 230 110 {}
N 230 110 240 110 {}
N 230 110 230 160 {}
N 230 160 280 160 {}
N 280 160 280 220 {}
N 280 140 280 160 {}
N 170 250 240 250 {}
N 160 250 170 250 {}
N 170 200 170 250 {}
N 120 200 170 200 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 120 280 120 360 {}
N 280 280 280 360 {}
N 200 390 200 400 {}
N 200 390 240 390 {}
N 160 390 200 390 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 220 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pnp__t1.sym} 160 360 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 240 360 0 0 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 200 400 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 280 430 0 0 {name=n2s_r5 lab=VSS}
C {n2s_lab.sym} 120 200 0 0 {name=n2s_n6 lab=net43}
C {n2s_lab.sym} 230 110 0 1 {name=n2s_n7 lab=net45}
C {n2s_note_net.sym} 285 316 0 0 {name=n2s_t8 txt=net48}
C {n2s_note_net.sym} 125 316 0 0 {name=n2s_t9 txt=net49}
