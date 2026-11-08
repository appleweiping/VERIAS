v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 100 600 330 {}
N 580 100 600 100 {}
N 440 100 520 100 {}
N 280 80 280 100 {}
N 320 250 400 250 {}
N 320 100 320 250 {}
N 320 100 380 100 {}
N 280 100 320 100 {}
N 20 100 280 100 {}
N 540 330 540 340 {}
N 600 330 620 330 {}
N 540 330 600 330 {}
N 440 330 540 330 {}
N 440 330 440 380 {}
N 440 280 440 330 {}
N 360 410 400 410 {}
N 360 350 360 410 {}
N 240 350 360 350 {}
N 170 350 240 350 {}
N 170 350 170 410 {}
N 170 410 200 410 {}
N 140 410 170 410 {}
N 240 350 240 380 {}
N 240 280 240 350 {}
N 100 310 170 310 {}
N 170 250 170 310 {}
N 170 250 200 250 {}
N 140 250 170 250 {}
N 100 310 100 380 {}
N 100 280 100 310 {}
N 50 440 100 440 {}
N 50 160 100 160 {}
C {n2s_vdd_pin.sym} 100 160 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 440 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 20 100 0 0 {name=n2s_p9 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 620 330 0 1 {name=n2s_p10 lab=VOUT sim_pinnumber=4}
C {n2s_res_v.sym} 90 160 0 0 {name=RS model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 140 220 0 1 {name=MB4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 380 0 1 {name=MB2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 220 0 0 {name=MB3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 380 0 0 {name=MB1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 220 0 0 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 380 0 0 {name=M11 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 530 340 0 0 {name=CL model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 20 0 0 {name=CE model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 440 90 0 1 {name=RZ model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 580 90 0 1 {name=CC model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 240 220 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 440 220 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 280 20 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 240 440 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 440 440 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 540 400 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 50 160 0 0 {name=n2s_n11 lab=VDD}
C {n2s_lab.sym} 50 440 0 0 {name=n2s_n12 lab=VSS}
C {n2s_lab.sym} 100 340 0 0 {name=n2s_n13 lab=net05}
C {n2s_lab.sym} 300 350 0 0 {name=n2s_n14 lab=net02}
C {n2s_lab.sym} 450 100 0 0 {name=n2s_n15 lab=net011}
C {n2s_lab.sym} 100 220 0 0 {name=n2s_n16 lab=net013}
