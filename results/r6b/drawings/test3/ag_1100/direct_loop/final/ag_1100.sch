v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1040 430 1040 460 {}
N 990 430 990 460 {}
N 940 430 940 460 {}
N 840 430 840 460 {}
N 740 430 740 460 {}
N 640 430 640 460 {}
N 1040 340 1040 370 {}
N 990 340 990 370 {}
N 940 340 940 370 {}
N 1040 340 1090 340 {}
N 990 340 1040 340 {}
N 940 340 990 340 {}
N 920 340 940 340 {}
N 840 340 840 370 {}
N 840 340 860 340 {}
N 820 340 840 340 {}
N 740 340 740 370 {}
N 740 340 760 340 {}
N 720 340 740 340 {}
N 640 340 640 370 {}
N 640 340 660 340 {}
N 620 340 640 340 {}
N 540 300 540 340 {}
N 540 340 560 340 {}
N 480 340 540 340 {}
N 480 340 480 400 {}
N 480 300 480 340 {}
N 420 170 420 270 {}
N 420 270 440 270 {}
N 410 430 440 430 {}
N 410 370 410 430 {}
N 360 370 410 370 {}
N 300 370 360 370 {}
N 240 370 300 370 {}
N 360 310 360 370 {}
N 300 340 300 370 {}
N 240 370 240 400 {}
N 240 340 240 370 {}
N 240 270 300 270 {}
N 300 270 300 280 {}
N 300 260 300 270 {}
N 240 270 240 280 {}
N 240 260 240 270 {}
N 360 200 360 250 {}
N 300 200 360 200 {}
N 240 200 300 200 {}
N 80 200 240 200 {}
N 80 340 140 340 {}
N 140 400 140 430 {}
N 140 430 200 430 {}
N 80 430 140 430 {}
C {n2s_vdd_pin.sym} 480 240 0 0 {name=n2s_p9 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 240 460 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 80 430 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 1090 340 0 1 {name=n2s_p15 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 80 340 0 0 {name=n2s_p12 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 80 200 0 0 {name=n2s_p13 lab=VB2 sim_pinnumber=6}
C {n2s_iopin.sym} 420 170 0 0 {name=n2s_p14 lab=VCONT1 sim_pinnumber=7}
C {n2s_nmos3__t1.sym} 200 400 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 130 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 230 200 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 230 280 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 290 200 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 290 280 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 350 250 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 440 400 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 240 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v_fv__t1.sym} 530 240 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 560 330 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 630 370 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 660 330 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 730 370 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 760 330 0 0 {name=L6 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 830 370 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 920 330 0 1 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 930 370 0 0 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 980 370 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 1030 370 0 0 {name=L7 model=inductor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 480 460 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 640 460 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 740 460 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 840 460 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 940 460 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 990 460 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 1040 460 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 540 240 0 0 {name=n2s_r10 lab=VDD}
