v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 450 440 480 {}
N 580 420 580 450 {}
N 300 420 300 450 {}
N 640 420 640 450 {}
N 580 450 640 450 {}
N 440 450 580 450 {}
N 300 450 440 450 {}
N 240 450 300 450 {}
N 240 420 240 450 {}
N 640 300 720 300 {}
N 580 360 640 360 {}
N 640 300 640 360 {}
N 160 300 240 300 {}
N 240 360 300 360 {}
N 240 300 240 360 {}
N 530 390 540 390 {}
N 340 390 350 390 {}
N 40 510 400 510 {}
N 680 390 840 390 {}
N 40 390 200 390 {}
N 780 200 840 200 {}
N 760 270 780 270 {}
N 780 200 780 270 {}
N 780 130 780 200 {}
N 760 130 780 130 {}
N 40 200 100 200 {}
N 100 270 120 270 {}
N 100 200 100 270 {}
N 100 130 100 200 {}
N 100 130 120 130 {}
N 640 190 690 190 {}
N 280 270 300 270 {}
N 300 220 300 270 {}
N 300 130 300 220 {}
N 280 130 300 130 {}
N 300 220 640 220 {}
N 640 220 640 240 {}
N 640 190 640 220 {}
N 640 160 640 190 {}
N 640 160 720 160 {}
N 580 270 600 270 {}
N 580 190 580 270 {}
N 580 130 580 190 {}
N 580 130 600 130 {}
N 240 190 580 190 {}
N 190 190 240 190 {}
N 240 190 240 240 {}
N 240 160 240 190 {}
N 160 160 240 160 {}
N 430 60 440 60 {}
C {n2s_iopin.sym} 40 200 0 0 {name=n2s_p8 lab=latch2 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=2}
C {n2s_iopin.sym} 190 190 0 0 {name=n2s_p15 lab=vout_p sim_pinnumber=3}
C {n2s_iopin.sym} 690 190 0 1 {name=n2s_p16 lab=vout_m sim_pinnumber=4}
C {n2s_iopin.sym} 840 200 0 1 {name=n2s_p9 lab=latch1 sim_pinnumber=5}
C {n2s_iopin.sym} 40 510 0 0 {name=n2s_p12 lab=latch3 sim_pinnumber=6}
C {n2s_iopin.sym} 40 390 0 0 {name=n2s_p10 lab=vinn sim_pinnumber=7}
C {n2s_iopin.sym} 840 390 0 1 {name=n2s_p11 lab=vinp sim_pinnumber=8}
C {n2s_iopin.sym} 530 390 0 0 {name=n2s_p14 lab=vrefn sim_pinnumber=9}
C {n2s_iopin.sym} 350 390 0 1 {name=n2s_p13 lab=vrefp sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 280 100 0 1 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 120 100 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 280 240 0 1 {name=M12 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 120 240 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 200 360 0 0 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 340 360 0 1 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 600 100 0 0 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 760 100 0 1 {name=M5 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 600 240 0 0 {name=M13 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 760 240 0 1 {name=M6 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 680 360 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 540 360 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 400 480 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 160 100 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 640 100 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 720 100 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 160 240 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_vdd.sym} 720 240 0 0 {name=n2s_r6 lab=vdd!}
C {n2s_gnd.sym} 440 540 0 0 {name=n2s_r7 lab=0}
C {n2s_lab.sym} 430 60 0 0 {name=n2s_n17 lab=vdd!}
C {n2s_vdd.sym} 440 60 0 0 {name=n2s_r18 lab=vdd!}
