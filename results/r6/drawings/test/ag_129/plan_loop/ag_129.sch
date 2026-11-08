v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 140 440 280 {}
N 240 280 440 280 {}
N 240 250 240 280 {}
N 240 250 250 250 {}
N 460 360 510 360 {}
N 460 350 460 360 {}
N 440 350 460 350 {}
N 440 280 440 350 {}
N 440 350 440 360 {}
N 240 530 250 530 {}
N 240 390 240 530 {}
N 240 390 400 390 {}
N 150 390 240 390 {}
N 160 530 170 530 {}
N 170 500 170 530 {}
N 170 500 320 500 {}
N 320 500 320 530 {}
N 310 530 320 530 {}
N 170 480 170 500 {}
N 120 480 170 480 {}
N 120 480 120 490 {}
N 120 490 120 500 {}
N 50 500 110 500 {}
N 110 490 110 500 {}
N 110 490 120 490 {}
N 280 140 280 150 {}
N 280 150 320 150 {}
N 320 110 400 110 {}
N 320 110 320 150 {}
N 310 250 320 250 {}
N 320 150 320 250 {}
N 50 390 90 390 {}
N 120 560 120 570 {}
N 440 420 440 430 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 390 0 0 {name=p6 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 510 360 0 1 {name=p7 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 50 500 0 0 {name=p5 lab=IB1 sim_pinnumber=5}
C {n2s_cap_v.sym} 270 80 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 310 240 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 380 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 500 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 250 520 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 120 570 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 320 150 0 0 {name=n8 lab=net02}
C {n2s_lab.sym} 240 390 0 0 {name=n9 lab=net30}
