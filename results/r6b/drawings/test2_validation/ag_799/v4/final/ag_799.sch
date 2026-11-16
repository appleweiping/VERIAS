v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 790 310 1180 310 {}
N 790 310 790 340 {}
N 790 280 790 310 {}
N 790 340 790 350 {}
N 750 340 790 340 {}
N 750 340 750 420 {}
N 580 420 750 420 {}
N 530 410 530 420 {}
N 530 420 580 420 {}
N 580 420 580 520 {}
N 560 520 580 520 {}
N 530 250 530 350 {}
N 450 250 530 250 {}
N 430 250 450 250 {}
N 290 110 450 110 {}
N 450 110 450 250 {}
N 530 250 630 250 {}
N 370 250 370 520 {}
N 320 250 320 350 {}
N 320 250 370 250 {}
N 290 250 320 250 {}
N 830 520 880 520 {}
N 880 520 890 520 {}
N 930 340 930 350 {}
N 880 520 880 610 {}
N 880 610 960 610 {}
N 960 340 960 610 {}
N 930 340 960 340 {}
N 930 280 930 340 {}
N 70 110 230 110 {}
N 70 110 70 250 {}
N 40 250 70 250 {}
N 70 250 90 250 {}
N 180 250 230 250 {}
N 150 250 180 250 {}
N 180 250 180 350 {}
N 790 210 790 220 {}
N 670 210 790 210 {}
N 670 210 670 220 {}
N 790 140 790 210 {}
N 440 520 440 620 {}
N 430 520 440 520 {}
N 440 520 500 520 {}
N 930 140 930 210 {}
N 930 210 930 220 {}
N 1050 210 1050 220 {}
N 930 210 1050 210 {}
N 850 70 860 70 {}
N 860 70 860 110 {}
N 860 110 890 110 {}
N 830 110 860 110 {}
N 860 340 860 380 {}
N 850 340 860 340 {}
N 860 380 890 380 {}
N 830 380 860 380 {}
N 850 210 860 210 {}
N 860 210 860 250 {}
N 860 250 890 250 {}
N 830 250 860 250 {}
N 930 410 930 490 {}
N 790 410 790 490 {}
N 670 280 670 300 {}
N 630 300 670 300 {}
N 1120 250 1120 260 {}
N 1090 250 1120 250 {}
N 440 680 440 690 {}
N 930 550 930 560 {}
N 790 550 790 560 {}
N 320 410 320 420 {}
N 180 410 180 420 {}
N 930 70 930 80 {}
N 790 70 790 80 {}
N 530 540 530 550 {}
N 400 270 400 280 {}
N 390 650 400 650 {}
N 120 270 120 280 {}
N 1050 280 1050 290 {}
C {n2s_vdd_pin.sym} 790 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1120 260 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p12 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 1180 310 0 1 {name=n2s_p13 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 850 210 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 850 340 0 0 {name=n2s_p10 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 850 70 0 0 {name=n2s_p11 lab=VB3 sim_pinnumber=7}
C {n2s_ipin.sym} 630 300 0 0 {name=n2s_p14 lab=IB1 sim_pinnumber=8}
C {n2s_ipin.sym} 390 650 0 0 {name=n2s_p15 lab=VCLK1 sim_pinnumber=9}
C {n2s_ipin.sym} 530 550 0 0 {name=n2s_p16 lab=VCLK2 sim_pinnumber=10}
C {n2s_cap_h__t1.sym} 290 100 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 830 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 890 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 90 230 0 0 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 290 240 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 370 230 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 630 220 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 830 220 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 890 220 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1090 220 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 140 350 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 280 350 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 520 350 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 830 350 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 890 350 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 370 510 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 500 500 0 0 {name=M18 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 830 490 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 890 490 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 400 620 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 930 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 180 420 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 320 420 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 790 560 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 930 560 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 440 690 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab_below.sym} 1050 290 0 0 {name=n2s_n17 lab=IB1}
C {n2s_lab_below.sym} 120 280 0 0 {name=n2s_n18 lab=VCLK1}
C {n2s_lab.sym} 280 380 0 1 {name=n2s_n19 lab=VCLK1}
C {n2s_lab_below.sym} 400 280 0 0 {name=n2s_n20 lab=VCLK2}
C {n2s_lab.sym} 140 380 0 1 {name=n2s_n21 lab=VCLK2}
C {n2s_lab.sym} 450 250 0 0 {name=n2s_n22 lab=net101}
C {n2s_lab.sym} 300 250 0 0 {name=n2s_n23 lab=net105}
C {n2s_lab.sym} 880 520 0 1 {name=n2s_n24 lab=net95}
C {n2s_lab.sym} 930 210 0 0 {name=n2s_n25 lab=net107}
C {n2s_lab.sym} 170 250 0 0 {name=n2s_n26 lab=net92}
C {n2s_lab.sym} 440 520 0 0 {name=n2s_n27 lab=net94}
C {n2s_lab.sym} 790 210 0 1 {name=n2s_n28 lab=net99}
C {n2s_note_net.sym} 795 446 0 0 {name=n2s_t29 txt=net110}
C {n2s_note_net.sym} 891 446 0 0 {name=n2s_t30 txt=net111}
