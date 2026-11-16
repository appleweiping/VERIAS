v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 440 150 {}
N 440 150 440 180 {}
N 120 140 120 150 {}
N 440 140 440 150 {}
N 40 150 120 150 {}
N 440 180 440 220 {}
N 700 250 720 250 {}
N 700 180 700 250 {}
N 440 180 700 180 {}
N 710 110 720 110 {}
N 710 110 710 180 {}
N 700 180 710 180 {}
N 760 190 760 220 {}
N 760 160 760 190 {}
N 500 110 690 110 {}
N 690 110 690 160 {}
N 690 160 760 160 {}
N 760 190 770 190 {}
N 770 150 770 190 {}
N 770 150 1080 150 {}
N 480 110 500 110 {}
N 1080 140 1080 150 {}
N 500 110 500 250 {}
N 480 250 500 250 {}
N 1080 150 1160 150 {}
N 760 140 760 160 {}
N 1040 390 1160 390 {}
N 960 390 1040 390 {}
N 630 670 1040 670 {}
N 1040 390 1040 670 {}
N 150 670 570 670 {}
N 150 390 150 670 {}
N 150 390 240 390 {}
N 40 390 150 390 {}
N 440 440 600 440 {}
N 440 430 440 440 {}
N 280 420 280 430 {}
N 280 430 440 430 {}
N 600 420 600 440 {}
N 760 420 760 430 {}
N 920 420 920 430 {}
N 760 430 920 430 {}
N 440 420 440 430 {}
N 600 470 600 500 {}
N 600 440 600 470 {}
N 760 430 760 470 {}
N 600 470 760 470 {}
N 760 280 760 350 {}
N 760 350 760 360 {}
N 1080 280 1080 340 {}
N 920 340 1080 340 {}
N 920 340 920 350 {}
N 760 350 920 350 {}
N 920 350 920 360 {}
N 120 280 120 340 {}
N 120 340 280 340 {}
N 280 340 280 350 {}
N 280 350 440 350 {}
N 440 280 440 350 {}
N 280 350 280 360 {}
N 440 350 440 360 {}
N 280 490 280 500 {}
N 280 480 280 490 {}
N 280 480 490 480 {}
N 490 390 490 480 {}
N 480 390 490 390 {}
N 230 490 280 490 {}
N 560 700 600 700 {}
N 600 690 600 700 {}
N 920 490 920 500 {}
N 920 490 960 490 {}
N 40 110 80 110 {}
N 920 560 920 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 600 350 600 360 {}
N 1080 210 1080 220 {}
N 120 210 120 220 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 710 390 720 390 {}
N 550 530 560 530 {}
N 550 390 560 390 {}
N 1120 250 1130 250 {}
N 70 250 80 250 {}
N 1120 110 1130 110 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 570 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1160 390 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 1160 150 0 1 {name=n2s_p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p15 lab=VCLK1 sim_pinnumber=7}
C {n2s_ipin.sym} 230 490 0 0 {name=n2s_p16 lab=VCLK2 sim_pinnumber=8}
C {n2s_ipin.sym} 960 490 0 1 {name=n2s_p17 lab=VCLK3 sim_pinnumber=9}
C {n2s_ipin.sym} 560 700 0 0 {name=n2s_p18 lab=VCLK4 sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 720 80 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1120 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 220 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 220 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1120 220 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 360 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 360 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 360 0 0 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 360 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 360 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 270 500 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 560 500 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 930 500 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 570 650 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 1080 210 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 600 350 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 600 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 1130 110 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 70 250 0 1 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 1130 250 0 0 {name=n2s_n21 lab=VCLK1}
C {n2s_lab.sym} 550 390 0 1 {name=n2s_n22 lab=VCLK1}
C {n2s_lab.sym} 550 530 0 1 {name=n2s_n23 lab=VCLK1}
C {n2s_lab.sym} 710 390 0 1 {name=n2s_n24 lab=VCLK3}
C {n2s_lab.sym} 440 430 0 1 {name=n2s_n25 lab=net16}
C {n2s_lab.sym} 280 350 0 0 {name=n2s_n26 lab=net11}
C {n2s_lab.sym} 760 350 0 0 {name=n2s_n27 lab=net26}
