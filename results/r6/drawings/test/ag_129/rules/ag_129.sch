v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 140 440 210 {}
N 440 210 480 210 {}
N 480 210 480 250 {}
N 470 250 480 250 {}
N 480 250 490 250 {}
N 490 250 510 250 {}
N 490 250 490 280 {}
N 440 280 490 280 {}
N 440 280 440 360 {}
N 280 150 390 150 {}
N 280 140 280 150 {}
N 390 110 390 150 {}
N 390 110 400 110 {}
N 390 150 390 250 {}
N 390 250 410 250 {}
N 310 250 330 250 {}
N 330 250 330 390 {}
N 330 390 400 390 {}
N 310 390 330 390 {}
N 160 390 220 390 {}
N 220 370 220 390 {}
N 120 340 120 360 {}
N 120 340 220 340 {}
N 220 340 220 370 {}
N 210 370 220 370 {}
N 220 390 250 390 {}
N 210 250 250 250 {}
N 440 420 440 430 {}
N 120 420 120 430 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 210 250 0 0 {name=p6 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 510 250 0 1 {name=p7 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 210 370 0 0 {name=p5 lab=IB1 sim_pinnumber=5}
C {n2s_cap_v.sym} 270 80 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 310 240 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 410 240 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 310 380 0 1 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 440 430 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 390 150 0 0 {name=n8 lab=net02}
C {n2s_lab.sym} 330 390 0 0 {name=n9 lab=net30}
