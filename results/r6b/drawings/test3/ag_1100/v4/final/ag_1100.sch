v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 360 250 360 260 {}
N 360 330 420 330 {}
N 360 260 360 330 {}
N 290 260 360 260 {}
N 290 250 290 260 {}
N 220 140 220 270 {}
N 220 270 220 300 {}
N 290 260 290 270 {}
N 220 270 290 270 {}
N 1080 290 1120 290 {}
N 1080 290 1080 300 {}
N 1010 290 1080 290 {}
N 1010 290 1010 300 {}
N 940 290 1010 290 {}
N 940 290 940 300 {}
N 940 220 940 290 {}
N 520 110 540 110 {}
N 460 220 520 220 {}
N 460 220 460 300 {}
N 460 150 460 220 {}
N 410 150 460 150 {}
N 410 140 410 150 {}
N 460 150 480 150 {}
N 480 140 480 150 {}
N 290 70 290 80 {}
N 220 70 290 70 {}
N 170 70 220 70 {}
N 290 70 360 70 {}
N 360 70 360 80 {}
N 220 70 220 80 {}
N 70 260 120 260 {}
N 120 250 120 260 {}
N 120 260 120 330 {}
N 120 330 180 330 {}
N 840 220 840 300 {}
N 840 220 880 220 {}
N 820 220 840 220 {}
N 720 220 720 300 {}
N 720 220 760 220 {}
N 700 220 720 220 {}
N 600 220 600 300 {}
N 600 220 640 220 {}
N 580 220 600 220 {}
N 360 160 360 190 {}
N 290 160 360 160 {}
N 290 160 290 190 {}
N 360 140 360 160 {}
N 290 140 290 160 {}
N 120 180 120 190 {}
N 70 180 120 180 {}
N 1080 360 1080 370 {}
N 1010 360 1010 370 {}
N 940 360 940 370 {}
N 840 360 840 370 {}
N 720 360 720 370 {}
N 600 360 600 370 {}
N 460 360 460 370 {}
N 220 360 220 370 {}
N 480 70 480 80 {}
N 410 70 410 80 {}
C {n2s_vdd_pin.sym} 410 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 370 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 70 260 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 1120 290 0 1 {name=n2s_p15 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 70 180 0 0 {name=n2s_p11 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 170 70 0 0 {name=n2s_p12 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 540 110 0 1 {name=n2s_p13 lab=VCONT1 sim_pinnumber=7}
C {n2s_ind_v_fv__t1.sym} 210 80 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 280 80 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 350 80 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 400 80 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 520 80 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 190 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 280 190 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 350 190 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 520 210 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 640 210 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 760 210 0 0 {name=L6 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 940 210 0 1 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 300 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 300 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 590 300 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 710 300 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 830 300 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 930 300 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 1000 300 0 0 {name=L7 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1070 300 0 0 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 480 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 460 370 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 600 370 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 720 370 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 840 370 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 940 370 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1010 370 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 1080 370 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 220 270 0 0 {name=n2s_n16 lab=net12}
C {n2s_lab.sym} 290 160 0 0 {name=n2s_n17 lab=net10}
C {n2s_lab.sym} 460 190 0 0 {name=n2s_n18 lab=net16}
C {n2s_lab.sym} 600 220 0 0 {name=n2s_n19 lab=net18}
C {n2s_lab.sym} 720 220 0 0 {name=n2s_n20 lab=net19}
C {n2s_lab.sym} 840 220 0 0 {name=n2s_n21 lab=net20}
