v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 140 500 210 {}
N 440 210 500 210 {}
N 500 210 500 250 {}
N 500 250 560 250 {}
N 560 250 560 260 {}
N 500 250 500 360 {}
N 160 110 170 110 {}
N 170 110 280 110 {}
N 120 140 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 260 {}
N 370 210 380 210 {}
N 370 110 460 110 {}
N 370 110 370 210 {}
N 320 140 320 210 {}
N 320 210 370 210 {}
N 320 210 320 260 {}
N 220 350 320 350 {}
N 320 320 320 350 {}
N 220 350 220 360 {}
N 120 350 220 350 {}
N 120 320 120 350 {}
N 420 370 430 370 {}
N 430 370 430 390 {}
N 260 390 430 390 {}
N 430 390 460 390 {}
N 360 290 400 290 {}
N 40 290 80 290 {}
N 500 420 500 430 {}
N 220 420 220 430 {}
N 500 70 500 80 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
N 560 320 560 330 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p8 lab=vinn sim_pinnumber=2}
C {n2s_ipin.sym} 420 370 0 0 {name=n2s_p7 lab=vbias sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 220 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=4}
C {n2s_ipin.sym} 400 290 0 1 {name=n2s_p9 lab=vinp sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 460 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 440 200 0 1 {name=C2 model=cap format="@name @@p @@n @model"}
C {n2s_nmos_bs3__t1.sym} 80 260 0 0 {name=M4 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 360 260 0 1 {name=M7 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_v__t1.sym} 550 260 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_nmos_bs3__t1.sym} 260 360 0 1 {name=M6 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 460 360 0 0 {name=M5 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 560 330 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd_named.sym} 500 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 220 350 0 0 {name=n2s_n10 lab=net8}
C {n2s_lab.sym} 320 210 0 0 {name=n2s_n11 lab=net14}
C {n2s_lab.sym} 500 210 0 0 {name=n2s_n12 lab=net17}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n13 lab=net9}
