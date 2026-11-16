v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 790 530 810 530 {}
N 810 250 810 530 {}
N 790 250 810 250 {}
N 1200 110 1210 110 {}
N 1200 390 1240 390 {}
N 1200 110 1200 390 {}
N 810 110 1200 110 {}
N 810 110 810 250 {}
N 470 110 810 110 {}
N 1440 570 1480 570 {}
N 1480 570 1510 570 {}
N 1440 570 1440 640 {}
N 1480 110 1480 570 {}
N 1270 110 1480 110 {}
N 1440 560 1440 570 {}
N 920 560 920 620 {}
N 920 620 920 640 {}
N 960 810 990 810 {}
N 920 620 990 620 {}
N 990 620 990 810 {}
N 990 810 1400 810 {}
N 1360 230 1370 230 {}
N 1370 230 1370 250 {}
N 960 250 1370 250 {}
N 1370 250 1400 250 {}
N 960 670 1370 670 {}
N 1360 650 1370 650 {}
N 1370 650 1370 670 {}
N 1370 670 1400 670 {}
N 1360 510 1370 510 {}
N 1370 510 1370 530 {}
N 960 530 1370 530 {}
N 1370 530 1400 530 {}
N 920 280 920 350 {}
N 920 350 920 500 {}
N 920 350 1080 350 {}
N 1080 350 1080 360 {}
N 1440 350 1440 500 {}
N 1280 350 1440 350 {}
N 1280 350 1280 360 {}
N 1440 280 1440 350 {}
N 470 250 600 250 {}
N 600 250 730 250 {}
N 600 250 600 360 {}
N 600 530 600 640 {}
N 600 530 730 530 {}
N 470 530 600 530 {}
N 150 250 280 250 {}
N 280 250 410 250 {}
N 280 250 280 360 {}
N 280 530 280 640 {}
N 150 530 280 530 {}
N 280 530 410 530 {}
N 1040 430 1080 430 {}
N 1080 420 1080 430 {}
N 1280 420 1280 460 {}
N 1080 460 1280 460 {}
N 1080 430 1080 460 {}
N 50 110 410 110 {}
N 920 700 920 780 {}
N 1440 700 1440 780 {}
N 1120 390 1150 390 {}
N 1150 390 1150 400 {}
N 50 530 90 530 {}
N 50 250 90 250 {}
N 320 390 360 390 {}
N 520 390 560 390 {}
N 1440 840 1440 850 {}
N 920 840 920 850 {}
N 600 700 600 710 {}
N 280 700 280 710 {}
N 600 420 600 430 {}
N 280 420 280 430 {}
N 1440 210 1440 220 {}
N 920 210 920 220 {}
N 320 670 330 670 {}
N 760 550 760 560 {}
N 760 270 760 280 {}
N 550 670 560 670 {}
N 120 550 120 560 {}
N 120 270 120 280 {}
C {n2s_vdd_pin.sym} 920 210 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 430 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 110 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 50 250 0 0 {name=n2s_p15 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 50 530 0 0 {name=n2s_p16 lab=VIN3 sim_pinnumber=5}
C {n2s_opin.sym} 1510 570 0 1 {name=n2s_p17 lab=VOUT1 sim_pinnumber=6}
C {n2s_ipin.sym} 1360 510 0 0 {name=n2s_p11 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 1360 650 0 0 {name=n2s_p12 lab=VB2 sim_pinnumber=8}
C {n2s_ipin.sym} 1360 230 0 0 {name=n2s_p13 lab=VB3 sim_pinnumber=9}
C {n2s_ipin.sym} 1040 430 0 0 {name=n2s_p10 lab=IB1 sim_pinnumber=10}
C {n2s_ipin.sym} 520 390 0 0 {name=n2s_p18 lab=VCLK1 sim_pinnumber=11}
C {n2s_ipin.sym} 360 390 0 1 {name=n2s_p19 lab=VCLK2 sim_pinnumber=12}
C {n2s_cap_h__t1.sym} 470 100 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 1210 100 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 90 230 0 0 {name=M18 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 470 240 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 730 230 0 0 {name=M19 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 960 220 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1400 220 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 320 360 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 560 360 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1120 360 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1240 360 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 90 510 0 0 {name=M20 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 470 520 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 730 510 0 0 {name=M21 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 960 500 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1400 500 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 320 640 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 560 640 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 640 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1400 640 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 780 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1400 780 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 1440 210 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 600 430 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 1150 400 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 280 710 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 600 710 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 920 850 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1440 850 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab_below.sym} 120 280 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab_below.sym} 120 560 0 0 {name=n2s_n21 lab=VCLK1}
C {n2s_lab.sym} 550 670 0 1 {name=n2s_n22 lab=VCLK1}
C {n2s_lab_below.sym} 760 280 0 0 {name=n2s_n23 lab=VCLK2}
C {n2s_lab_below.sym} 760 560 0 0 {name=n2s_n24 lab=VCLK2}
C {n2s_lab.sym} 330 670 0 0 {name=n2s_n25 lab=VCLK2}
C {n2s_lab.sym} 810 110 0 0 {name=n2s_n26 lab=net75}
C {n2s_lab.sym} 920 620 0 0 {name=n2s_n27 lab=net77}
C {n2s_lab.sym} 280 530 0 0 {name=n2s_n28 lab=net66}
C {n2s_lab.sym} 280 250 0 0 {name=n2s_n29 lab=net68}
C {n2s_lab.sym} 600 530 0 0 {name=n2s_n30 lab=net73}
C {n2s_lab.sym} 600 250 0 0 {name=n2s_n31 lab=net74}
C {n2s_lab.sym} 1440 350 0 0 {name=n2s_n32 lab=net81}
C {n2s_lab.sym} 920 350 0 0 {name=n2s_n33 lab=net86}
C {n2s_note_net.sym} 1445 736 0 0 {name=n2s_t34 txt=net88}
C {n2s_note_net.sym} 925 736 0 0 {name=n2s_t35 txt=net89}
