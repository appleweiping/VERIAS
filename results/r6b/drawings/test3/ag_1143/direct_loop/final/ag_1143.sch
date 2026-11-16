v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -10 360 20 360 {}
N -10 60 20 60 {}
N 980 230 980 300 {}
N 980 230 1020 230 {}
N 980 170 1020 170 {}
N 1020 230 1020 300 {}
N 1020 170 1020 230 {}
N 1020 120 1020 170 {}
N 860 170 920 170 {}
N 860 140 920 140 {}
N 920 120 920 140 {}
N 790 210 790 230 {}
N 790 230 820 230 {}
N 860 260 860 300 {}
N 860 170 860 200 {}
N 860 140 860 170 {}
N 860 120 860 140 {}
N 80 230 80 300 {}
N 20 230 80 230 {}
N 20 170 60 170 {}
N 20 230 20 300 {}
N 20 170 20 230 {}
N 20 120 20 170 {}
N 120 170 180 170 {}
N 120 140 180 140 {}
N 120 120 120 140 {}
N 250 210 250 230 {}
N 220 230 250 230 {}
N 180 260 180 300 {}
N 180 170 180 200 {}
N 180 140 180 170 {}
N 180 120 180 140 {}
N 740 240 740 290 {}
N 680 290 680 300 {}
N 780 330 820 330 {}
N 780 290 780 330 {}
N 740 290 780 290 {}
N 680 290 740 290 {}
N 620 290 680 290 {}
N 300 180 340 180 {}
N 300 240 300 260 {}
N 360 260 360 300 {}
N 220 330 260 330 {}
N 260 260 260 330 {}
N 260 260 300 260 {}
N 300 260 360 260 {}
N 360 260 420 260 {}
N 460 330 490 330 {}
N 490 290 490 330 {}
N 490 290 620 290 {}
N 550 330 580 330 {}
N 550 260 550 330 {}
N 420 260 550 260 {}
N 620 290 620 300 {}
N 620 240 620 290 {}
N 420 260 420 300 {}
N 420 240 420 260 {}
N 620 150 620 180 {}
N 520 150 620 150 {}
N 420 150 520 150 {}
N 420 150 420 180 {}
N 520 120 520 150 {}
N 260 140 300 140 {}
N 360 90 360 140 {}
N 300 140 360 140 {}
N 300 120 300 140 {}
N 360 90 480 90 {}
N 340 90 360 90 {}
C {n2s_vdd_pin.sym} 20 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 20 360 0 0 {name=n2s_p11 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 340 180 0 1 {name=n2s_p22 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 260 140 0 0 {name=n2s_p21 lab=IB1 sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 340 60 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 60 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 410 180 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 610 180 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 460 300 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 300 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 350 300 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 670 300 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 290 180 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 730 180 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 170 60 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 110 60 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 220 200 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 300 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 60 160 0 0 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 10 60 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 10 300 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 70 300 0 0 {name=C7 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 850 60 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 910 60 0 0 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 820 200 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 820 300 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 980 160 0 1 {name=C8 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1010 60 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1010 300 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 970 300 0 0 {name=C9 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 120 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 180 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 300 60 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 520 60 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 860 60 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 920 60 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 1020 60 0 0 {name=n2s_r8 lab=VDD}
C {n2s_vdd.sym} 250 210 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 790 210 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd_named.sym} 80 360 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 180 360 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 360 360 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 420 360 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 620 360 0 0 {name=n2s_r16 lab=VSS}
C {n2s_gnd_named.sym} 680 360 0 0 {name=n2s_r17 lab=VSS}
C {n2s_gnd_named.sym} 860 360 0 0 {name=n2s_r18 lab=VSS}
C {n2s_gnd_named.sym} 980 360 0 0 {name=n2s_r19 lab=VSS}
C {n2s_gnd_named.sym} 1020 360 0 0 {name=n2s_r20 lab=VSS}
C {n2s_lab.sym} -10 60 0 0 {name=n2s_n23 lab=VDD}
C {n2s_lab.sym} -10 360 0 0 {name=n2s_n24 lab=VSS}
C {n2s_lab.sym} 740 180 0 0 {name=n2s_n25 lab=VB1}
