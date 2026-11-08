v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 330 110 560 110 {}
N 330 110 330 160 {}
N 280 160 330 160 {}
N 280 140 280 160 {}
N 280 160 280 500 {}
N 320 110 330 110 {}
N 760 350 760 440 {}
N 600 350 760 350 {}
N 600 280 600 350 {}
N 760 440 890 440 {}
N 600 350 600 360 {}
N 890 330 890 440 {}
N 890 330 980 330 {}
N 980 330 980 420 {}
N 980 420 1000 420 {}
N 760 440 760 500 {}
N 890 440 920 440 {}
N 920 420 920 440 {}
N 160 530 180 530 {}
N 180 530 220 530 {}
N 320 530 560 530 {}
N 320 530 320 620 {}
N 220 620 320 620 {}
N 220 530 220 620 {}
N 180 480 180 530 {}
N 120 480 180 480 {}
N 120 480 120 490 {}
N 120 490 120 500 {}
N 50 500 110 500 {}
N 110 490 110 500 {}
N 110 490 120 490 {}
N 220 530 240 530 {}
N 920 450 920 500 {}
N 920 450 960 450 {}
N 960 350 960 450 {}
N 920 350 960 350 {}
N 920 350 920 360 {}
N 600 420 600 500 {}
N 600 140 600 220 {}
N 520 390 560 390 {}
N 520 250 560 250 {}
N 920 560 920 570 {}
N 760 560 760 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 500 0 0 {name=p8 lab=IB1 sim_pinnumber=3}
C {n2s_ipin.sym} 520 250 0 0 {name=p9 lab=VCONT1 sim_pinnumber=4}
C {n2s_ipin.sym} 520 390 0 0 {name=p10 lab=VCONT2 sim_pinnumber=5}
C {n2s_opin.sym} 1000 420 0 1 {name=p11 lab=VCONT3 sim_pinnumber=6}
C {n2s_pmos3.sym} 320 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 220 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 500 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 750 500 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 910 500 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 280 570 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 600 570 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 760 570 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 280 160 0 0 {name=n12 lab=net04}
C {n2s_note_net.sym} 933 455 0 0 {name=t13 txt=net025}
C {n2s_note_net.sym} 605 176 0 0 {name=t14 txt=net026}
C {n2s_note_net.sym} 605 456 0 0 {name=t15 txt=net027}
