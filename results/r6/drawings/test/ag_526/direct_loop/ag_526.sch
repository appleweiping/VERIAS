v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 110 340 200 340 {}
N 110 110 200 110 {}
N 600 260 680 260 {}
N 500 260 600 260 {}
N 600 260 600 280 {}
N 600 190 600 260 {}
N 640 160 640 180 {}
N 600 160 640 160 {}
N 600 110 600 130 {}
N 500 160 500 200 {}
N 500 160 560 160 {}
N 110 260 200 260 {}
N 200 260 300 260 {}
N 200 260 200 280 {}
N 200 190 200 260 {}
N 160 160 160 180 {}
N 160 160 200 160 {}
N 200 110 200 130 {}
N 300 160 300 200 {}
N 240 160 300 160 {}
N 400 160 440 160 {}
N 360 160 400 160 {}
N 400 120 400 160 {}
C {n2s_vdd_pin.sym} 400 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 180 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 110 260 0 0 {name=n2s_p5 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 680 260 0 1 {name=n2s_p9 lab=IB2 sim_pinnumber=4}
C {n2s_res_v.sym} 390 60 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 360 150 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 500 150 0 1 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 130 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 200 110 0 0 {name=n2s_r2 lab=VDD}
C {n2s_cap_v.sym} 290 200 0 0 {name=C4 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 190 280 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 200 340 0 0 {name=n2s_r4 lab=VSS}
C {n2s_nmos4.sym} 560 130 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 110 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 640 180 0 0 {name=n2s_r7 lab=VSS}
C {n2s_cap_v_fv.sym} 490 200 0 0 {name=C5 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 280 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 600 340 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 110 110 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 110 340 0 0 {name=n2s_n11 lab=VSS}
