v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 810 570 810 {}
N 560 810 560 840 {}
N 560 840 700 840 {}
N 700 110 700 840 {}
N 470 110 700 110 {}
N 630 810 660 810 {}
N 660 500 660 810 {}
N 560 500 660 500 {}
N 560 500 560 530 {}
N 560 530 570 530 {}
N 240 630 280 630 {}
N 320 670 330 670 {}
N 330 630 330 670 {}
N 280 630 330 630 {}
N 120 630 240 630 {}
N 120 630 120 640 {}
N 280 630 280 640 {}
N 240 530 240 630 {}
N 240 530 250 530 {}
N 210 530 240 530 {}
N 600 620 600 640 {}
N 630 530 640 530 {}
N 640 530 640 610 {}
N 600 610 640 610 {}
N 600 610 600 620 {}
N 440 620 600 620 {}
N 440 620 440 640 {}
N 440 560 440 620 {}
N 600 280 600 290 {}
N 630 280 640 280 {}
N 630 280 630 290 {}
N 600 290 630 290 {}
N 600 290 600 320 {}
N 600 320 600 360 {}
N 440 320 600 320 {}
N 440 280 440 320 {}
N 440 320 440 360 {}
N 310 530 400 530 {}
N 440 420 440 500 {}
N 370 110 410 110 {}
N 380 380 380 390 {}
N 380 390 400 390 {}
N 600 700 600 710 {}
N 440 700 440 710 {}
N 280 700 280 710 {}
N 120 700 120 710 {}
N 600 420 600 430 {}
N 600 210 600 220 {}
N 440 210 440 220 {}
C {n2s_vdd_pin.sym} 440 210 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 600 430 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 370 110 0 0 {name=p10 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 640 280 0 1 {name=p11 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 210 530 0 0 {name=p9 lab=IB1 sim_pinnumber=5}
C {n2s_res_h.sym} 410 100 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 430 220 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 220 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 360 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 310 520 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 570 520 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 640 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 640 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 640 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 590 640 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 570 800 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 210 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 380 380 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 120 710 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 280 710 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 440 710 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 600 710 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 440 620 0 0 {name=n12 lab=net02}
C {n2s_note_net.sym} 574 97 0 0 {name=t13 txt=net1}
C {n2s_note_net.sym} 593 487 0 0 {name=t14 txt=net010}
C {n2s_note_net.sym} 338 517 0 0 {name=t15 txt=net012}
C {n2s_note_net.sym} 445 456 0 0 {name=t16 txt=net022}
