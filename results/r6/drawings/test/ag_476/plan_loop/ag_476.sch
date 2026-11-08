v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 720 150 720 250 {}
N 920 140 920 150 {}
N 720 150 920 150 {}
N 720 140 720 150 {}
N 920 150 920 160 {}
N 920 160 1120 160 {}
N 1120 160 1120 240 {}
N 1150 250 1200 250 {}
N 1150 240 1150 250 {}
N 1120 240 1150 240 {}
N 1120 240 1120 250 {}
N 690 580 720 580 {}
N 690 580 690 620 {}
N 550 620 690 620 {}
N 720 580 720 590 {}
N 720 480 720 570 {}
N 920 570 920 590 {}
N 720 570 920 570 {}
N 720 570 720 580 {}
N 120 410 320 410 {}
N 320 410 320 420 {}
N 90 410 120 410 {}
N 90 410 90 420 {}
N 50 420 90 420 {}
N 120 410 120 420 {}
N 320 410 370 410 {}
N 370 410 370 450 {}
N 360 450 370 450 {}
N 370 450 490 450 {}
N 150 620 290 620 {}
N 350 620 490 620 {}
N 550 450 680 450 {}
N 720 310 720 420 {}
N 50 620 90 620 {}
N 660 270 660 280 {}
N 660 280 680 280 {}
N 920 650 920 660 {}
N 720 650 720 660 {}
N 320 480 320 490 {}
N 120 480 120 490 {}
N 1120 310 1120 320 {}
N 920 70 920 80 {}
N 720 70 720 80 {}
C {n2s_vdd_pin.sym} 720 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1120 320 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 620 0 0 {name=p10 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 1200 250 0 1 {name=p11 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 50 420 0 0 {name=p9 lab=IB1 sim_pinnumber=5}
C {n2s_ind_v.sym} 710 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 250 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1110 250 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 420 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 420 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 550 440 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 420 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 610 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 290 610 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 490 610 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 710 590 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 910 590 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 920 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 660 270 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 120 490 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 320 490 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 720 660 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 920 660 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 720 570 0 0 {name=n12 lab=net02}
C {n2s_note_net.sym} 403 607 0 0 {name=t13 txt=net010}
C {n2s_note_net.sym} 209 607 0 0 {name=t14 txt=net1}
C {n2s_note_net.sym} 598 437 0 0 {name=t15 txt=net012}
C {n2s_note_net.sym} 725 361 0 0 {name=t16 txt=net022}
