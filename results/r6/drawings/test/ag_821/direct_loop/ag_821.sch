v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 30 300 80 300 {}
N 30 60 80 60 {}
N 390 230 390 250 {}
N 360 230 390 230 {}
N 170 230 170 250 {}
N 170 230 200 230 {}
N 200 190 300 190 {}
N 300 190 300 230 {}
N 300 230 320 230 {}
N 260 180 360 180 {}
N 260 180 260 230 {}
N 240 230 260 230 {}
N 460 160 510 160 {}
N 360 160 460 160 {}
N 60 160 110 160 {}
N 110 160 200 160 {}
N 360 180 360 200 {}
N 360 160 360 180 {}
N 360 140 360 160 {}
N 200 190 200 200 {}
N 200 160 200 190 {}
N 200 140 200 160 {}
C {n2s_vdd_pin.sym} 200 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 200 260 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 160 0 0 {name=n2s_p9 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 510 160 0 1 {name=n2s_p10 lab=VOUT2 sim_pinnumber=4}
C {n2s_ind_v.sym} 190 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 350 80 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 200 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 100 160 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 450 160 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 360 80 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 360 260 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 170 250 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 390 250 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 110 220 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 460 220 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 30 60 0 0 {name=n2s_n11 lab=VDD}
C {n2s_vdd.sym} 80 60 0 0 {name=n2s_r12 lab=VDD}
C {n2s_lab.sym} 30 300 0 0 {name=n2s_n13 lab=VSS}
C {n2s_gnd_named.sym} 80 300 0 0 {name=n2s_r14 lab=VSS}
