v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 110 350 110 {}
N 270 110 340 110 {}
N 390 140 390 160 {}
N 340 110 340 160 {}
N 340 160 390 160 {}
N 390 160 390 500 {}
N 230 280 230 300 {}
N 70 420 70 500 {}
N 30 420 70 420 {}
N 30 390 30 420 {}
N 30 390 40 390 {}
N 230 360 230 500 {}
N 230 300 230 360 {}
N 30 360 30 390 {}
N 30 360 230 360 {}
N 230 300 270 300 {}
N 440 530 440 630 {}
N 390 630 440 630 {}
N 440 530 470 530 {}
N 340 630 390 630 {}
N 340 630 340 670 {}
N 270 670 340 670 {}
N 390 630 390 640 {}
N 340 670 350 670 {}
N 430 530 440 530 {}
N 100 390 120 390 {}
N 120 390 120 620 {}
N 70 620 120 620 {}
N 70 620 70 640 {}
N 230 560 230 640 {}
N 230 140 230 220 {}
N 280 510 310 510 {}
N 280 510 280 530 {}
N 270 530 280 530 {}
N 270 250 310 250 {}
N 70 700 70 710 {}
N 230 700 230 710 {}
N 390 700 390 710 {}
N 70 560 70 570 {}
N 390 560 390 570 {}
N 230 70 230 80 {}
N 390 70 390 80 {}
C {n2s_vdd_pin.sym} 390 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 390 570 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 470 530 0 1 {name=p8 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 310 250 0 1 {name=p9 lab=VCONT1 sim_pinnumber=4}
C {n2s_iopin.sym} 310 510 0 1 {name=p10 lab=VCONT2 sim_pinnumber=5}
C {n2s_iopin.sym} 270 300 0 1 {name=p11 lab=VCONT3 sim_pinnumber=6}
C {n2s_pmos3.sym} 350 80 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 270 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 270 220 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 100 380 0 1 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 430 500 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 270 500 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 80 500 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 350 640 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 270 640 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 80 640 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 230 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 70 570 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 390 710 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 230 710 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 70 710 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 340 110 0 0 {name=n12 lab=net04}
C {n2s_note_net.sym} 78 625 0 0 {name=t13 txt=net025}
C {n2s_note_net.sym} 235 176 0 0 {name=t14 txt=net026}
C {n2s_note_net.sym} 235 596 0 0 {name=t15 txt=net027}
