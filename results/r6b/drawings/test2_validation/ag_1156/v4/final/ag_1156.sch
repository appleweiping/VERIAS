v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 680 280 680 290 {}
N 680 290 710 290 {}
N 710 110 710 290 {}
N 710 110 730 110 {}
N 680 290 680 390 {}
N 620 390 680 390 {}
N 340 530 350 530 {}
N 350 460 350 530 {}
N 350 460 680 460 {}
N 680 390 680 460 {}
N 680 460 680 500 {}
N 250 110 260 110 {}
N 260 110 260 290 {}
N 260 290 300 290 {}
N 300 280 300 290 {}
N 300 290 300 390 {}
N 300 390 360 390 {}
N 300 490 300 500 {}
N 370 530 640 530 {}
N 370 490 370 530 {}
N 300 490 370 490 {}
N 300 390 300 490 {}
N 490 140 490 190 {}
N 680 190 680 220 {}
N 490 190 680 190 {}
N 300 190 300 220 {}
N 300 190 490 190 {}
N 210 140 210 350 {}
N 210 350 210 500 {}
N 120 350 210 350 {}
N 120 350 120 360 {}
N 770 350 860 350 {}
N 860 350 860 360 {}
N 770 140 770 350 {}
N 770 350 770 500 {}
N 440 110 450 110 {}
N 390 150 440 150 {}
N 440 110 440 150 {}
N 390 140 390 150 {}
N 340 150 390 150 {}
N 430 110 440 110 {}
N 520 370 530 370 {}
N 530 370 530 390 {}
N 530 390 560 390 {}
N 420 390 530 390 {}
N 490 60 490 80 {}
N 390 60 490 60 {}
N 390 60 390 70 {}
N 350 70 390 70 {}
N 390 70 390 80 {}
N 860 420 860 500 {}
N 120 420 120 500 {}
N 860 560 860 570 {}
N 770 560 770 570 {}
N 680 560 680 570 {}
N 300 560 300 570 {}
N 210 560 210 570 {}
N 120 560 120 570 {}
N 770 70 770 80 {}
N 210 70 210 80 {}
C {n2s_vdd_pin.sym} 210 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 350 70 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=3}
C {n2s_ipin.sym} 340 150 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=4}
C {n2s_ipin.sym} 520 370 0 0 {name=n2s_p11 lab=VCONT1 sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 250 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 430 80 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 450 80 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 730 80 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v_fv__t1.sym} 290 220 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 690 220 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 110 360 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 360 380 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 620 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 870 360 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 500 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 200 500 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 340 500 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 640 500 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 780 500 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 870 500 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 770 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 210 570 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 300 570 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 680 570 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 770 570 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 860 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab_below.sym} 300 290 0 0 {name=n2s_n12 lab=net10}
C {n2s_lab_below.sym} 680 290 0 0 {name=n2s_n13 lab=net22}
C {n2s_lab.sym} 490 190 0 0 {name=n2s_n14 lab=net11}
C {n2s_lab.sym} 770 350 0 0 {name=n2s_n15 lab=net17}
C {n2s_lab.sym} 210 350 0 0 {name=n2s_n16 lab=net7}
C {n2s_note_net.sym} 125 456 0 0 {name=n2s_t17 txt=net21}
C {n2s_note_net.sym} 865 456 0 0 {name=n2s_t18 txt=net25}
