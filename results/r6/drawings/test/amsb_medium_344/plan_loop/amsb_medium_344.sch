v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 140 600 150 {}
N 600 150 650 150 {}
N 650 110 650 150 {}
N 650 110 720 110 {}
N 720 110 730 110 {}
N 570 150 600 150 {}
N 570 140 570 150 {}
N 50 140 570 140 {}
N 720 110 720 390 {}
N 720 390 880 390 {}
N 440 490 440 500 {}
N 480 530 880 530 {}
N 480 480 480 530 {}
N 440 480 480 480 {}
N 440 480 440 490 {}
N 390 530 400 530 {}
N 390 490 440 490 {}
N 390 490 390 530 {}
N 160 530 390 530 {}
N 440 420 440 480 {}
N 920 490 920 500 {}
N 1030 110 1050 110 {}
N 1030 110 1030 490 {}
N 920 490 1030 490 {}
N 1240 490 1240 500 {}
N 1030 490 1240 490 {}
N 1270 500 1320 500 {}
N 1270 490 1270 500 {}
N 1240 490 1270 490 {}
N 920 420 920 490 {}
N 120 440 120 500 {}
N 120 440 170 440 {}
N 170 390 170 440 {}
N 170 390 400 390 {}
N 120 420 120 440 {}
N 160 390 170 390 {}
N 790 110 800 110 {}
N 800 80 800 110 {}
N 800 80 1120 80 {}
N 1120 80 1120 110 {}
N 1110 110 1120 110 {}
N 120 280 120 360 {}
N 1240 560 1240 570 {}
N 920 560 920 570 {}
N 440 560 440 570 {}
N 120 560 120 570 {}
N 920 350 920 360 {}
N 440 350 440 360 {}
N 120 210 120 220 {}
N 600 70 600 80 {}
C {n2s_vdd_pin.sym} 600 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 140 0 0 {name=p9 lab=VIN sim_pinnumber=3}
C {n2s_opin.sym} 1320 500 0 1 {name=p10 lab=VOUT sim_pinnumber=4}
C {n2s_cap_v.sym} 590 80 0 0 {name=CE model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 790 100 0 1 {name=RZ model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1050 100 0 0 {name=CC model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=RS model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 360 0 1 {name=MB4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 360 0 0 {name=MB3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 360 0 0 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 500 0 1 {name=MB2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=MB1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 500 0 0 {name=M11 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1230 500 0 0 {name=CL model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 120 210 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 440 350 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 920 350 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 440 570 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 1240 570 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 390 530 0 0 {name=n11 lab=net02}
C {n2s_lab.sym} 120 440 0 0 {name=n12 lab=net05}
C {n2s_note_net.sym} 943 67 0 0 {name=t13 txt=net011}
C {n2s_note_net.sym} 125 316 0 0 {name=t14 txt=net013}
