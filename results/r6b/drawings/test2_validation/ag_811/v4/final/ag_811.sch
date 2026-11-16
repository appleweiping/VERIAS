v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1050 850 1090 850 {}
N 1050 850 1050 920 {}
N 790 390 1010 390 {}
N 1090 390 1090 850 {}
N 1010 390 1090 390 {}
N 1010 110 1010 390 {}
N 980 110 1010 110 {}
N 1050 840 1050 850 {}
N 1090 850 1120 850 {}
N 700 430 700 670 {}
N 700 670 720 670 {}
N 700 390 700 430 {}
N 700 390 730 390 {}
N 520 430 700 430 {}
N 330 470 520 470 {}
N 510 610 520 610 {}
N 520 470 520 610 {}
N 520 430 520 470 {}
N 520 110 520 430 {}
N 520 110 530 110 {}
N 560 900 560 920 {}
N 560 900 630 900 {}
N 630 900 630 1090 {}
N 630 1090 1010 1090 {}
N 600 1090 630 1090 {}
N 560 840 560 900 {}
N 560 560 560 740 {}
N 850 630 850 640 {}
N 850 630 930 630 {}
N 930 630 930 740 {}
N 560 740 930 740 {}
N 560 740 560 780 {}
N 1050 560 1050 610 {}
N 760 610 760 640 {}
N 760 610 1050 610 {}
N 1050 610 1050 780 {}
N 980 530 1010 530 {}
N 970 510 980 510 {}
N 980 510 980 530 {}
N 600 530 980 530 {}
N 970 930 980 930 {}
N 980 930 980 950 {}
N 980 950 1010 950 {}
N 600 950 980 950 {}
N 600 810 980 810 {}
N 970 790 980 790 {}
N 980 790 980 810 {}
N 980 810 1010 810 {}
N 50 610 70 610 {}
N 70 610 90 610 {}
N 70 470 70 610 {}
N 70 470 270 470 {}
N 660 110 730 110 {}
N 590 110 660 110 {}
N 660 110 660 220 {}
N 850 110 850 220 {}
N 790 110 850 110 {}
N 850 110 920 110 {}
N 390 610 450 610 {}
N 330 610 390 610 {}
N 390 610 390 720 {}
N 150 610 210 610 {}
N 210 610 210 720 {}
N 210 610 270 610 {}
N 850 700 850 710 {}
N 760 710 850 710 {}
N 760 700 760 710 {}
N 760 710 760 720 {}
N 720 720 760 720 {}
N 1050 980 1050 1060 {}
N 560 980 560 1060 {}
N 900 670 900 680 {}
N 890 670 900 670 {}
N 1050 1120 1050 1130 {}
N 560 1120 560 1130 {}
N 390 780 390 790 {}
N 210 780 210 790 {}
N 850 280 850 290 {}
N 660 280 660 290 {}
N 1050 490 1050 500 {}
N 560 490 560 500 {}
N 50 750 170 750 {}
N 480 630 480 640 {}
N 800 250 810 250 {}
N 610 250 620 250 {}
N 120 630 120 650 {}
N 50 650 120 650 {}
N 430 750 440 750 {}
N 950 130 950 140 {}
N 560 130 560 140 {}
C {n2s_vdd_pin.sym} 560 490 0 0 {name=n2s_p3 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 660 290 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 610 0 0 {name=n2s_p14 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 1120 850 0 1 {name=n2s_p15 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 970 790 0 0 {name=n2s_p11 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 970 930 0 0 {name=n2s_p12 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 970 510 0 0 {name=n2s_p13 lab=VB3 sim_pinnumber=7}
C {n2s_ipin.sym} 720 720 0 0 {name=n2s_p10 lab=IB1 sim_pinnumber=8}
C {n2s_ipin.sym} 50 650 0 0 {name=n2s_p16 lab=VCLK1 sim_pinnumber=9}
C {n2s_ipin.sym} 50 750 0 0 {name=n2s_p17 lab=VCLK2 sim_pinnumber=10}
C {n2s_sw_n3_h__t1.sym} 530 90 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 730 100 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 920 90 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 620 220 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 810 220 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 730 380 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 330 460 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 600 500 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1010 500 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 90 590 0 0 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 330 600 0 1 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 450 590 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 640 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 890 640 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 170 720 0 0 {name=M18 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_sw3__t1.sym} 430 720 0 1 {name=M19 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 600 780 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1010 780 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 920 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1010 920 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 1060 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1010 1060 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 850 290 0 0 {name=n2s_r2 lab=VSS}
C {n2s_vdd.sym} 1050 490 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 900 680 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 210 790 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 390 790 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 560 1130 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1050 1130 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab_below.sym} 560 140 0 0 {name=n2s_n18 lab=VCLK1}
C {n2s_lab_below.sym} 950 140 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 440 750 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 610 250 0 1 {name=n2s_n21 lab=VCLK2}
C {n2s_lab.sym} 800 250 0 1 {name=n2s_n22 lab=VCLK2}
C {n2s_lab_below.sym} 480 640 0 0 {name=n2s_n23 lab=VCLK2}
C {n2s_lab.sym} 520 430 0 0 {name=n2s_n24 lab=net109}
C {n2s_lab.sym} 560 900 0 0 {name=n2s_n25 lab=net121}
C {n2s_lab.sym} 210 610 0 0 {name=n2s_n26 lab=net106}
C {n2s_lab.sym} 390 610 0 0 {name=n2s_n27 lab=net108}
C {n2s_lab.sym} 660 110 0 0 {name=n2s_n28 lab=net111}
C {n2s_lab.sym} 850 110 0 0 {name=n2s_n29 lab=net114}
C {n2s_lab.sym} 1050 610 0 1 {name=n2s_n30 lab=net118}
C {n2s_lab.sym} 560 740 0 0 {name=n2s_n31 lab=net119}
C {n2s_note_net.sym} 565 1016 0 0 {name=n2s_t32 txt=net117}
C {n2s_note_net.sym} 1055 1016 0 0 {name=n2s_t33 txt=net120}
