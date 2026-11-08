v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 530 360 530 {}
N 70 500 300 500 {}
N 300 410 300 500 {}
N 300 410 360 410 {}
N 460 530 520 530 {}
N 460 470 460 530 {}
N 400 470 460 470 {}
N 400 470 400 500 {}
N 400 440 400 470 {}
N 180 360 180 410 {}
N 180 410 200 410 {}
N 110 360 110 380 {}
N 240 360 240 380 {}
N 400 360 400 380 {}
N 240 360 400 360 {}
N 180 360 240 360 {}
N 110 360 180 360 {}
N 70 360 110 360 {}
N 560 160 560 500 {}
N 400 160 400 300 {}
N 460 130 520 130 {}
N 460 130 460 300 {}
N 400 300 460 300 {}
N 240 300 400 300 {}
N 240 280 240 300 {}
N 70 250 200 250 {}
N 180 130 180 190 {}
N 180 130 200 130 {}
N 110 160 110 190 {}
N 180 190 240 190 {}
N 110 190 180 190 {}
N 70 190 110 190 {}
N 240 190 240 220 {}
N 240 160 240 190 {}
N 320 130 360 130 {}
N 320 60 320 130 {}
N 70 60 320 60 {}
C {n2s_vdd_pin.sym} 110 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 110 440 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 70 360 0 0 {name=n2s_p12 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 70 190 0 0 {name=n2s_p10 lab=IB2 sim_pinnumber=4}
C {n2s_iopin.sym} 70 250 0 0 {name=n2s_p11 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 70 60 0 0 {name=n2s_p9 lab=VCONT2 sim_pinnumber=6}
C {n2s_iopin.sym} 70 500 0 0 {name=n2s_p13 lab=VCONT3 sim_pinnumber=7}
C {n2s_iopin.sym} 70 530 0 0 {name=n2s_p14 lab=VCONT4 sim_pinnumber=8}
C {n2s_cap_v.sym} 100 100 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 100 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 220 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 100 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 520 100 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 100 380 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 380 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 380 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 240 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 560 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 240 440 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 400 560 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 560 560 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 460 220 0 0 {name=n2s_n15 lab=net10}
C {n2s_lab.sym} 460 500 0 0 {name=n2s_n16 lab=net12}
C {n2s_lab.sym} 560 330 0 0 {name=n2s_n17 lab=net20}
