v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 270 740 270 {}
N 450 270 500 270 {}
N 820 250 860 250 {}
N 820 360 820 420 {}
N 820 250 820 360 {}
N 820 100 820 250 {}
N 600 320 600 420 {}
N 660 300 660 320 {}
N 600 320 660 320 {}
N 540 320 600 320 {}
N 540 300 540 320 {}
N 760 70 780 70 {}
N 760 70 760 150 {}
N 660 150 760 150 {}
N 660 150 660 240 {}
N 660 100 660 150 {}
N 540 120 600 120 {}
N 600 70 600 120 {}
N 600 70 620 70 {}
N 580 70 600 70 {}
N 540 150 540 240 {}
N 540 120 540 150 {}
N 540 100 540 120 {}
N 460 150 540 150 {}
N 460 70 460 150 {}
N 420 70 460 70 {}
N 340 360 760 360 {}
N 340 250 340 360 {}
N 340 190 380 190 {}
N 380 190 380 420 {}
N 380 100 380 190 {}
N 520 390 520 450 {}
N 520 450 560 450 {}
N 420 450 520 450 {}
N 740 450 780 450 {}
N 740 390 740 450 {}
N 520 390 740 390 {}
N 280 390 520 390 {}
N 280 390 280 450 {}
N 200 450 280 450 {}
N 180 450 200 450 {}
N 140 320 200 320 {}
N 200 320 200 450 {}
N 200 270 200 320 {}
N 180 270 200 270 {}
N 140 350 140 420 {}
N 140 320 140 350 {}
N 140 300 140 320 {}
N 200 220 300 220 {}
N 140 220 200 220 {}
N 200 170 200 220 {}
N 180 170 200 170 {}
N 140 220 140 240 {}
N 140 200 140 220 {}
N 140 120 200 120 {}
N 200 70 200 120 {}
N 180 70 200 70 {}
N 140 120 140 140 {}
N 140 100 140 120 {}
N 0 350 40 350 {}
N 0 350 0 450 {}
N 40 350 140 350 {}
N 40 350 40 420 {}
N 40 120 40 350 {}
N 10 50 40 50 {}
N 40 50 40 60 {}
N 40 40 40 50 {}
C {n2s_vdd_pin.sym} 40 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 860 250 0 1 {name=n2s_p15 lab=Vo sim_pinnumber=2}
C {n2s_iopin.sym} 450 270 0 0 {name=n2s_p13 lab=Vin_m sim_pinnumber=3}
C {n2s_iopin.sym} 740 270 0 1 {name=n2s_p14 lab=Vin_p sim_pinnumber=4}
C {n2s_vsrc__t1.sym} 20 60 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_nmos3__t1.sym} 0 420 0 0 {name=M10 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 180 40 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 180 140 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 180 240 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 180 420 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 40 0 1 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 300 190 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 420 420 0 1 {name=M13 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 40 0 1 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 620 40 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 500 240 0 0 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 700 240 0 1 {name=M15 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 560 420 0 0 {name=M14 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 780 40 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 780 420 0 0 {name=M12 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 760 350 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_vdd.sym} 140 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 380 40 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 540 40 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 660 40 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 820 40 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd.sym} 40 480 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 140 480 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 380 480 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 600 480 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 820 480 0 0 {name=n2s_r11 lab=0}
C {n2s_lab.sym} 10 50 0 0 {name=n2s_n12 lab=VDD}
