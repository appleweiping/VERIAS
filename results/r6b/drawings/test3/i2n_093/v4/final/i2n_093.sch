v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 860 110 880 110 {}
N 860 110 860 160 {}
N 180 160 860 160 {}
N 180 110 180 160 {}
N 120 160 180 160 {}
N 120 160 120 220 {}
N 120 140 120 160 {}
N 180 110 400 110 {}
N 160 110 180 110 {}
N 690 390 880 390 {}
N 690 320 690 390 {}
N 690 320 730 320 {}
N 600 320 690 320 {}
N 600 320 600 360 {}
N 600 280 600 320 {}
N 920 140 920 150 {}
N 920 150 990 150 {}
N 920 150 920 320 {}
N 790 320 920 320 {}
N 920 320 920 360 {}
N 280 190 280 220 {}
N 280 190 440 190 {}
N 600 190 600 220 {}
N 440 190 600 190 {}
N 440 140 440 190 {}
N 280 280 280 340 {}
N 280 340 330 340 {}
N 330 340 330 390 {}
N 320 390 330 390 {}
N 280 340 280 360 {}
N 330 390 560 390 {}
N 120 280 120 350 {}
N 120 350 120 360 {}
N 120 350 170 350 {}
N 170 350 170 390 {}
N 160 390 170 390 {}
N 640 250 680 250 {}
N 220 250 240 250 {}
N 920 70 920 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 920 420 920 430 {}
N 600 420 600 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
C {n2s_ipin.sym} 680 250 0 1 {name=n2s_p9 lab=INP sim_pinnumber=1}
C {n2s_opin.sym} 990 150 0 1 {name=n2s_p10 lab=OUT sim_pinnumber=2}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VCC sim_pinnumber=3}
C {n2s_ipin.sym} 220 250 0 0 {name=n2s_p8 lab=INN sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M5 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M4 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 880 80 0 0 {name=M3 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 220 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_pmos_bs3__t1.sym} 240 220 0 0 {name=M6 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 640 220 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 730 310 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 160 360 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 360 0 1 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 360 0 0 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 880 360 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VCC}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r3 lab=VCC}
C {n2s_gnd.sym} 120 430 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 280 430 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 600 430 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 920 430 0 0 {name=n2s_r7 lab=0}
C {n2s_lab.sym} 440 190 0 0 {name=n2s_n11 lab=net12}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n12 lab=net9}
C {n2s_lab.sym} 280 340 0 0 {name=n2s_n13 lab=net11}
C {n2s_lab.sym} 600 320 0 0 {name=n2s_n14 lab=net22}
C {n2s_lab.sym} 120 350 0 0 {name=n2s_n15 lab=net7}
