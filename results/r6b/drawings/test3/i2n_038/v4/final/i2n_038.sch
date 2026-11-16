v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 150 {}
N 120 150 290 150 {}
N 40 150 120 150 {}
N 290 180 290 220 {}
N 290 150 290 180 {}
N 290 140 290 150 {}
N 290 180 430 180 {}
N 430 250 450 250 {}
N 430 180 430 250 {}
N 430 110 430 180 {}
N 430 110 450 110 {}
N 660 140 660 150 {}
N 660 150 740 150 {}
N 490 150 660 150 {}
N 490 210 490 220 {}
N 490 150 490 210 {}
N 490 140 490 150 {}
N 350 210 490 210 {}
N 330 250 350 250 {}
N 350 210 350 250 {}
N 350 110 350 210 {}
N 330 110 350 110 {}
N 390 490 390 500 {}
N 490 430 570 430 {}
N 570 420 570 430 {}
N 490 420 490 430 {}
N 490 430 490 490 {}
N 390 490 490 490 {}
N 290 490 390 490 {}
N 290 430 290 490 {}
N 290 420 290 430 {}
N 210 430 290 430 {}
N 210 420 210 430 {}
N 210 340 210 360 {}
N 120 280 120 340 {}
N 120 340 210 340 {}
N 210 340 290 340 {}
N 290 340 290 360 {}
N 290 280 290 340 {}
N 570 340 570 360 {}
N 660 280 660 340 {}
N 570 340 660 340 {}
N 490 340 570 340 {}
N 490 340 490 360 {}
N 490 280 490 340 {}
N 610 390 740 390 {}
N 40 390 170 390 {}
N 440 390 450 390 {}
N 440 350 440 390 {}
N 330 390 370 390 {}
N 310 530 350 530 {}
N 40 110 80 110 {}
N 700 110 740 110 {}
N 660 210 660 220 {}
N 120 210 120 220 {}
N 660 70 660 80 {}
N 490 70 490 80 {}
N 290 70 290 80 {}
N 120 70 120 80 {}
N 70 250 80 250 {}
N 700 250 710 250 {}
N 390 560 390 570 {}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p15 lab=latch2 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=2}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p11 lab=vout_p sim_pinnumber=3}
C {n2s_opin.sym} 740 150 0 1 {name=n2s_p10 lab=vout_m sim_pinnumber=4}
C {n2s_ipin.sym} 740 110 0 1 {name=n2s_p14 lab=latch1 sim_pinnumber=5}
C {n2s_ipin.sym} 310 530 0 0 {name=n2s_p16 lab=latch3 sim_pinnumber=6}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p8 lab=vinn sim_pinnumber=7}
C {n2s_ipin.sym} 740 390 0 1 {name=n2s_p9 lab=vinp sim_pinnumber=8}
C {n2s_ipin.sym} 440 350 0 0 {name=n2s_p12 lab=vrefn sim_pinnumber=9}
C {n2s_ipin.sym} 370 390 0 1 {name=n2s_p13 lab=vrefp sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 330 80 0 1 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 450 80 0 0 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 700 80 0 1 {name=M5 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 220 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 330 220 0 1 {name=M12 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 450 220 0 0 {name=M13 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 700 220 0 1 {name=M6 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 170 360 0 0 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 330 360 0 1 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 450 360 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 610 360 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 350 500 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 290 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 490 70 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 660 70 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_vdd.sym} 660 210 0 0 {name=n2s_r6 lab=vdd!}
C {n2s_gnd.sym} 390 570 0 0 {name=n2s_r7 lab=0}
C {n2s_lab.sym} 710 250 0 0 {name=n2s_n17 lab=latch1}
C {n2s_lab.sym} 70 250 0 1 {name=n2s_n18 lab=latch2}
C {n2s_lab.sym} 290 430 0 1 {name=n2s_n19 lab=net4}
C {n2s_lab.sym} 490 340 0 0 {name=n2s_n20 lab=net1}
C {n2s_lab.sym} 210 340 0 0 {name=n2s_n21 lab=net2}
