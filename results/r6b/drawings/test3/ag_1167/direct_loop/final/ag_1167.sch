v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 840 170 840 {}
N 870 770 870 840 {}
N 170 770 170 840 {}
N 740 790 740 840 {}
N 300 790 300 840 {}
N 740 840 790 840 {}
N 790 760 790 780 {}
N 740 760 790 760 {}
N 250 840 300 840 {}
N 250 760 250 780 {}
N 250 760 300 760 {}
N 870 710 990 710 {}
N 820 710 870 710 {}
N 170 710 220 710 {}
N 50 710 170 710 {}
N 740 710 760 710 {}
N 280 710 300 710 {}
N 300 680 540 680 {}
N 540 680 540 760 {}
N 540 760 700 760 {}
N 500 660 740 660 {}
N 500 660 500 760 {}
N 340 760 500 760 {}
N 740 710 740 730 {}
N 740 660 740 710 {}
N 740 640 740 660 {}
N 300 710 300 730 {}
N 300 680 300 710 {}
N 300 640 300 680 {}
N 570 470 570 490 {}
N 520 470 570 470 {}
N 410 470 420 470 {}
N 300 530 320 530 {}
N 380 530 440 530 {}
N 440 530 520 530 {}
N 520 500 520 530 {}
N 720 410 740 410 {}
N 620 410 660 410 {}
N 520 410 620 410 {}
N 520 410 520 440 {}
N 570 270 570 290 {}
N 520 270 570 270 {}
N 410 270 420 270 {}
N 300 390 320 390 {}
N 300 330 320 330 {}
N 380 330 380 390 {}
N 380 330 440 330 {}
N 440 330 520 330 {}
N 520 300 520 330 {}
N 720 270 740 270 {}
N 720 210 740 210 {}
N 660 210 660 270 {}
N 620 210 660 210 {}
N 520 210 620 210 {}
N 520 210 520 240 {}
N 50 40 160 40 {}
N 880 190 880 240 {}
N 880 240 930 240 {}
N 930 160 930 180 {}
N 880 160 930 160 {}
N 740 160 840 160 {}
N 960 120 990 120 {}
N 880 120 900 120 {}
N 880 120 880 130 {}
N 880 100 880 120 {}
N 740 410 740 580 {}
N 740 270 740 410 {}
N 740 210 740 270 {}
N 740 160 740 210 {}
N 740 100 740 160 {}
N 300 530 300 580 {}
N 300 390 300 530 {}
N 300 330 300 390 {}
N 300 160 300 330 {}
N 300 100 300 160 {}
N 160 190 160 240 {}
N 110 240 160 240 {}
N 110 160 110 180 {}
N 110 160 160 160 {}
N 200 160 300 160 {}
N 50 120 80 120 {}
N 140 120 160 120 {}
N 160 120 160 130 {}
N 160 100 160 120 {}
C {n2s_vdd_pin.sym} 160 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 240 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 120 0 0 {name=n2s_p6 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 990 120 0 1 {name=n2s_p8 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 410 270 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 410 470 0 0 {name=n2s_p14 lab=VB2 sim_pinnumber=6}
C {n2s_iopin.sym} 50 710 0 0 {name=n2s_p18 lab=VCONT1 sim_pinnumber=7}
C {n2s_iopin.sym} 990 710 0 1 {name=n2s_p19 lab=VCONT2 sim_pinnumber=8}
C {n2s_vdd.sym} 300 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 740 40 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 880 40 0 0 {name=n2s_r4 lab=VDD}
C {n2s_ind_v__t1.sym} 150 40 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 290 40 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 730 40 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 870 40 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos4__t1.sym} 200 130 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_v__t1.sym} 100 180 0 0 {name=R10 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 80 110 0 0 {name=C13 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos4__t1.sym} 840 130 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_gnd_named.sym} 880 240 0 0 {name=n2s_r7 lab=VSS}
C {n2s_res_v__t1.sym} 920 180 0 0 {name=R11 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 960 110 0 1 {name=C15 model=capacitor format="@name @@p @@n @model"}
C {n2s_lab.sym} 50 40 0 0 {name=n2s_n9 lab=VDD}
C {n2s_nmos4__t1.sym} 480 240 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 480 260 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 560 290 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 570 350 0 0 {name=n2s_r11 lab=VSS}
C {n2s_res_v__t1.sym} 610 210 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 620 270 0 0 {name=n2s_r12 lab=VSS}
C {n2s_cap_h__t1.sym} 660 200 0 0 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 660 260 0 0 {name=C7 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 430 330 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 440 390 0 0 {name=n2s_r13 lab=VSS}
C {n2s_cap_h__t1.sym} 380 320 0 1 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 380 380 0 1 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos4__t1.sym} 480 440 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_h__t1.sym} 480 460 0 1 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 560 490 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 570 550 0 0 {name=n2s_r15 lab=VSS}
C {n2s_res_v__t1.sym} 610 410 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 620 470 0 0 {name=n2s_r16 lab=VSS}
C {n2s_cap_h__t1.sym} 660 400 0 0 {name=C12 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 430 530 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 440 590 0 0 {name=n2s_r17 lab=VSS}
C {n2s_cap_h__t1.sym} 380 520 0 1 {name=C10 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 290 580 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 730 580 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos4__t1.sym} 340 730 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 700 730 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_cap_h__t1.sym} 220 700 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 160 710 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 820 700 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 860 710 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 240 780 0 0 {name=R8 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 780 780 0 0 {name=R9 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 300 840 0 0 {name=n2s_r20 lab=VSS}
C {n2s_gnd_named.sym} 740 840 0 0 {name=n2s_r21 lab=VSS}
C {n2s_gnd_named.sym} 170 840 0 0 {name=n2s_r22 lab=VSS}
C {n2s_gnd_named.sym} 870 840 0 0 {name=n2s_r23 lab=VSS}
C {n2s_lab.sym} 50 840 0 0 {name=n2s_n24 lab=VSS}
C {n2s_vdd.sym} 820 420 0 0 {name=n2s_r25 lab=VDD}
C {n2s_cap_v__t1.sym} 810 420 0 0 {name=C8 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 820 480 0 0 {name=n2s_r26 lab=VSS}
C {n2s_vdd.sym} 880 420 0 0 {name=n2s_r27 lab=VDD}
C {n2s_cap_v__t1.sym} 870 420 0 0 {name=C14 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 880 480 0 0 {name=n2s_r28 lab=VSS}
C {n2s_vdd.sym} 940 420 0 0 {name=n2s_r29 lab=VDD}
C {n2s_cap_v__t1.sym} 930 420 0 0 {name=C16 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 940 480 0 0 {name=n2s_r30 lab=VSS}
