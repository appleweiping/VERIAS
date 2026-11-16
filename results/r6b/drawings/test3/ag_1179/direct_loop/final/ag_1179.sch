v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 330 490 360 490 {}
N 400 440 400 460 {}
N 480 420 480 440 {}
N 320 420 320 440 {}
N 540 420 540 440 {}
N 480 440 540 440 {}
N 400 440 480 440 {}
N 320 440 400 440 {}
N 260 440 320 440 {}
N 260 420 260 440 {}
N 400 340 400 390 {}
N 400 390 440 390 {}
N 360 390 400 390 {}
N 480 340 480 360 {}
N 480 340 540 340 {}
N 540 340 540 360 {}
N 540 320 540 340 {}
N 320 340 320 360 {}
N 260 340 320 340 {}
N 260 340 260 360 {}
N 260 320 260 340 {}
N 660 160 660 460 {}
N 140 160 140 460 {}
N 440 240 440 250 {}
N 360 240 360 260 {}
N 440 240 480 240 {}
N 360 240 440 240 {}
N 320 240 360 240 {}
N 600 130 620 130 {}
N 600 130 600 200 {}
N 540 200 600 200 {}
N 370 200 540 200 {}
N 370 130 370 200 {}
N 300 130 370 130 {}
N 540 240 540 260 {}
N 540 200 540 240 {}
N 540 160 540 200 {}
N 430 130 500 130 {}
N 430 130 430 180 {}
N 260 180 430 180 {}
N 200 180 260 180 {}
N 200 130 200 180 {}
N 180 130 200 130 {}
N 260 240 260 260 {}
N 260 180 260 240 {}
N 260 160 260 180 {}
C {n2s_vdd_pin.sym} 140 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 310 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 330 490 0 0 {name=n2s_p11 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 360 260 0 0 {name=n2s_p9 lab=VCONT1 sim_pinnumber=4}
C {n2s_iopin.sym} 400 340 0 0 {name=n2s_p10 lab=VCONT2 sim_pinnumber=5}
C {n2s_pmos_bs3__t1.sym} 180 100 0 1 {name=M5 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 300 100 0 1 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 500 100 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 620 100 0 0 {name=M6 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 320 230 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 480 230 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 430 250 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 250 260 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 530 260 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 250 360 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 360 360 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 440 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 530 360 0 0 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 360 460 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 130 460 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 650 460 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 540 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 660 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 400 520 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 140 520 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 660 520 0 0 {name=n2s_r8 lab=VSS}
