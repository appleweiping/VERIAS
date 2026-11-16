v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 90 720 90 {}
N 700 90 700 140 {}
N 370 140 700 140 {}
N 370 90 370 140 {}
N 370 90 380 90 {}
N 180 90 370 90 {}
N 160 90 180 90 {}
N 120 120 120 160 {}
N 180 90 180 160 {}
N 120 160 180 160 {}
N 120 160 120 180 {}
N 820 270 820 280 {}
N 820 270 900 270 {}
N 760 270 820 270 {}
N 720 240 760 240 {}
N 760 270 760 280 {}
N 760 240 760 270 {}
N 760 120 760 240 {}
N 520 260 520 280 {}
N 520 240 520 260 {}
N 520 260 630 260 {}
N 630 310 720 310 {}
N 630 260 630 310 {}
N 630 240 630 260 {}
N 630 240 660 240 {}
N 420 170 520 170 {}
N 520 170 520 180 {}
N 420 120 420 170 {}
N 320 170 420 170 {}
N 320 170 320 180 {}
N 370 310 480 310 {}
N 320 260 320 280 {}
N 320 240 320 260 {}
N 370 260 370 310 {}
N 320 260 370 260 {}
N 360 310 370 310 {}
N 160 310 170 310 {}
N 170 260 170 310 {}
N 120 260 170 260 {}
N 120 240 120 260 {}
N 120 260 120 280 {}
N 560 210 600 210 {}
N 240 210 280 210 {}
N 760 50 760 60 {}
N 420 50 420 60 {}
N 120 50 120 60 {}
N 820 340 820 350 {}
N 760 340 760 350 {}
N 520 340 520 350 {}
N 320 340 320 350 {}
N 120 340 120 350 {}
C {n2s_ipin.sym} 600 210 0 1 {name=n2s_p10 lab=Vin2 sim_pinnumber=1}
C {n2s_ipin.sym} 240 210 0 0 {name=n2s_p9 lab=Vin1 sim_pinnumber=2}
C {n2s_opin.sym} 900 270 0 1 {name=n2s_p11 lab=Vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 50 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 160 60 0 1 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 380 60 0 0 {name=M5 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 720 60 0 0 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 180 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_pmos_bs3__t1.sym} 280 180 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 560 180 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 720 230 0 1 {name=C2 model=cap format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 160 280 0 1 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 280 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 280 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 280 0 0 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 810 280 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_vdd.sym} 420 50 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 760 50 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_gnd.sym} 120 350 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 320 350 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 520 350 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 760 350 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 820 350 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 420 170 0 0 {name=n2s_n12 lab=net1}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n13 lab=net2}
C {n2s_lab.sym} 520 260 0 0 {name=n2s_n14 lab=net5}
C {n2s_lab.sym} 320 260 0 0 {name=n2s_n15 lab=net6}
C {n2s_lab.sym} 120 260 0 0 {name=n2s_n16 lab=net4}
