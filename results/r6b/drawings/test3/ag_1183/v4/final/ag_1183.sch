v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 650 480 650 500 {}
N 470 480 650 480 {}
N 470 440 470 480 {}
N 470 420 470 440 {}
N 220 560 220 570 {}
N 220 570 280 570 {}
N 280 440 280 570 {}
N 280 440 470 440 {}
N 890 420 890 430 {}
N 830 430 890 430 {}
N 830 420 830 430 {}
N 650 470 650 480 {}
N 650 470 830 470 {}
N 830 430 830 470 {}
N 770 250 830 250 {}
N 830 140 830 250 {}
N 830 250 830 320 {}
N 510 390 520 390 {}
N 520 320 520 390 {}
N 520 320 830 320 {}
N 830 320 830 360 {}
N 470 250 530 250 {}
N 470 140 470 250 {}
N 470 250 470 340 {}
N 470 340 470 360 {}
N 540 390 790 390 {}
N 540 340 540 390 {}
N 470 340 540 340 {}
N 580 530 610 530 {}
N 370 530 580 530 {}
N 320 480 370 480 {}
N 370 480 370 530 {}
N 320 420 320 480 {}
N 580 510 580 530 {}
N 570 510 580 510 {}
N 320 480 320 500 {}
N 360 530 370 530 {}
N 220 350 220 360 {}
N 220 350 260 350 {}
N 260 350 260 390 {}
N 260 390 280 390 {}
N 220 340 220 350 {}
N 120 340 220 340 {}
N 120 340 120 500 {}
N 120 280 120 340 {}
N 680 250 710 250 {}
N 590 250 680 250 {}
N 680 230 680 250 {}
N 670 230 680 230 {}
N 220 420 220 500 {}
N 120 210 120 220 {}
N 70 210 120 210 {}
N 40 390 180 390 {}
N 40 530 80 530 {}
N 650 560 650 570 {}
N 320 560 320 570 {}
N 120 560 120 570 {}
N 890 350 890 360 {}
N 320 350 320 360 {}
N 830 70 830 80 {}
N 470 70 470 80 {}
C {n2s_vdd_pin.sym} 470 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 70 210 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 570 510 0 0 {name=n2s_p8 lab=IB1 sim_pinnumber=4}
C {n2s_ipin.sym} 670 230 0 0 {name=n2s_p10 lab=VCONT1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 530 0 0 {name=n2s_p11 lab=VCONT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p12 lab=VCONT3 sim_pinnumber=7}
C {n2s_ind_v__t1.sym} 460 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 840 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 590 240 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 710 240 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 360 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 510 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 790 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 880 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 500 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v_fv__t1.sym} 210 500 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 360 500 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 610 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 830 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 320 350 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 890 350 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 320 570 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 650 570 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 470 440 0 0 {name=n2s_n13 lab=net18}
C {n2s_lab.sym} 470 250 0 0 {name=n2s_n14 lab=net12}
C {n2s_lab.sym} 150 340 0 0 {name=n2s_n15 lab=net13}
C {n2s_lab.sym} 830 250 0 0 {name=n2s_n16 lab=net21}
C {n2s_note_net.sym} 225 456 0 0 {name=n2s_t17 txt=net25}
