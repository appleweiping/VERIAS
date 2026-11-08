v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 330 170 340 {}
N 170 330 200 330 {}
N 200 280 200 300 {}
N 270 280 270 330 {}
N 200 280 270 280 {}
N 120 280 200 280 {}
N 90 280 120 280 {}
N 270 330 300 330 {}
N 240 330 270 330 {}
N 360 330 400 330 {}
N 90 480 120 480 {}
N 180 480 230 480 {}
N 290 480 340 480 {}
N 440 480 500 480 {}
N 400 480 440 480 {}
N 440 360 440 480 {}
N 470 330 470 340 {}
N 440 330 470 330 {}
N 440 260 440 300 {}
N 470 230 470 240 {}
N 440 230 470 230 {}
N 370 220 370 230 {}
N 370 230 400 230 {}
N 560 160 560 180 {}
N 560 160 620 160 {}
N 500 160 560 160 {}
N 440 160 500 160 {}
N 500 140 500 160 {}
N 440 160 440 200 {}
N 440 140 440 160 {}
C {n2s_vdd_pin.sym} 440 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 560 240 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 90 480 0 0 {name=n2s_p10 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 620 160 0 1 {name=n2s_p4 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 90 280 0 0 {name=n2s_p14 lab=IB1 sim_pinnumber=5}
C {n2s_ind_v.sym} 430 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 490 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 500 80 0 0 {name=n2s_r2 lab=VDD}
C {n2s_cap_v.sym} 550 180 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 200 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 370 220 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 470 240 0 0 {name=n2s_r6 lab=VSS}
C {n2s_nmos4.sym} 400 300 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 470 340 0 0 {name=n2s_r7 lab=VSS}
C {n2s_ind_v.sym} 430 480 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 440 540 0 0 {name=n2s_r8 lab=VSS}
C {n2s_cap_v.sym} 490 480 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 500 540 0 0 {name=n2s_r9 lab=VSS}
C {n2s_ind_h.sym} 340 470 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 230 470 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 120 470 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 360 320 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 300 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 200 360 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 170 340 0 0 {name=n2s_r12 lab=VSS}
C {n2s_cap_v.sym} 110 280 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 120 340 0 0 {name=n2s_r13 lab=VSS}
