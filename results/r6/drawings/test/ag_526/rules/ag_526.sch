v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 150 250 170 250 {}
N 160 110 170 110 {}
N 170 110 170 250 {}
N 170 250 170 390 {}
N 170 390 250 390 {}
N 280 140 280 210 {}
N 240 210 280 210 {}
N 240 210 240 250 {}
N 240 250 250 250 {}
N 240 250 240 280 {}
N 240 280 320 280 {}
N 320 280 320 390 {}
N 310 390 320 390 {}
N 120 140 120 210 {}
N 80 210 120 210 {}
N 80 210 80 250 {}
N 70 250 80 250 {}
N 50 250 70 250 {}
N 80 250 90 250 {}
N 70 250 70 280 {}
N 70 280 120 280 {}
N 120 280 120 360 {}
N 470 250 480 250 {}
N 480 210 480 250 {}
N 440 210 480 210 {}
N 440 160 440 210 {}
N 400 160 440 160 {}
N 440 140 440 160 {}
N 480 250 480 280 {}
N 440 280 480 280 {}
N 440 280 440 360 {}
N 340 110 400 110 {}
N 340 110 340 250 {}
N 310 250 340 250 {}
N 340 250 410 250 {}
N 440 420 440 430 {}
N 120 420 120 430 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 400 160 0 0 {name=p6 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 50 250 0 0 {name=p7 lab=IB2 sim_pinnumber=4}
C {n2s_nmos3.sym} 160 80 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 80 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 240 0 0 {name=C5 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 250 240 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 410 240 0 0 {name=C4 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 360 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 250 380 0 0 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 360 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=r3 lab=VDD}
C {n2s_gnd_named.sym} 440 430 0 0 {name=r5 lab=VSS}
C {n2s_lab.sym} 170 250 0 0 {name=n8 lab=net013}
C {n2s_lab.sym} 340 250 0 0 {name=n9 lab=net08}
C {n2s_note_net.sym} 266 267 0 0 {name=t10 txt=net02}
