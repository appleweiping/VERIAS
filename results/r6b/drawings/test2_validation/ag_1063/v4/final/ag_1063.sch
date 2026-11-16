v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 750 500 920 {}
N 220 750 500 750 {}
N 220 420 220 750 {}
N 500 750 780 750 {}
N 780 420 780 750 {}
N 120 700 120 780 {}
N 120 780 300 780 {}
N 300 780 300 920 {}
N 300 390 300 780 {}
N 300 390 360 390 {}
N 220 150 300 150 {}
N 220 140 220 150 {}
N 300 150 300 200 {}
N 300 200 300 220 {}
N 300 200 640 200 {}
N 640 250 660 250 {}
N 640 200 640 250 {}
N 650 110 660 110 {}
N 650 110 650 200 {}
N 640 200 650 200 {}
N 300 140 300 150 {}
N 700 140 700 150 {}
N 700 150 700 180 {}
N 700 180 700 220 {}
N 700 150 780 150 {}
N 780 140 780 150 {}
N 630 180 700 180 {}
N 630 110 630 180 {}
N 360 110 630 110 {}
N 340 110 360 110 {}
N 340 250 360 250 {}
N 360 110 360 250 {}
N 500 630 500 640 {}
N 400 630 500 630 {}
N 400 430 400 630 {}
N 600 420 600 430 {}
N 400 430 600 430 {}
N 400 420 400 430 {}
N 120 290 220 290 {}
N 120 280 120 290 {}
N 220 290 220 360 {}
N 220 290 300 290 {}
N 300 280 300 290 {}
N 300 290 300 300 {}
N 300 300 400 300 {}
N 400 300 400 360 {}
N 880 280 880 290 {}
N 780 290 880 290 {}
N 780 290 780 360 {}
N 600 300 600 360 {}
N 600 300 700 300 {}
N 700 290 700 300 {}
N 700 280 700 290 {}
N 700 290 780 290 {}
N 60 250 80 250 {}
N 60 110 60 250 {}
N 60 110 180 110 {}
N 40 250 60 250 {}
N 820 110 930 110 {}
N 930 110 930 180 {}
N 920 250 930 250 {}
N 930 180 930 250 {}
N 930 180 940 180 {}
N 60 670 80 670 {}
N 40 670 60 670 {}
N 60 670 60 810 {}
N 60 810 80 810 {}
N 820 390 960 390 {}
N 40 390 180 390 {}
N 120 840 120 920 {}
N 120 560 120 640 {}
N 640 390 680 390 {}
N 40 530 80 530 {}
N 500 980 500 990 {}
N 300 980 300 990 {}
N 120 980 120 990 {}
N 500 700 500 710 {}
N 120 490 120 500 {}
N 880 210 880 220 {}
N 120 210 120 220 {}
N 780 70 780 80 {}
N 700 70 700 80 {}
N 300 70 300 80 {}
N 220 70 220 80 {}
N 450 950 460 950 {}
N 540 670 550 670 {}
N 70 950 80 950 {}
C {n2s_vdd_pin.sym} 220 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 500 710 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 960 390 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 40 530 0 0 {name=n2s_p15 lab=VCLK1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 670 0 0 {name=n2s_p16 lab=VCLK2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p17 lab=VCLK3 sim_pinnumber=7}
C {n2s_ipin.sym} 680 390 0 1 {name=n2s_p12 lab=VCM1 sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 180 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 340 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 660 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 820 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 220 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 220 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 660 220 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 920 220 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 360 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 360 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 640 360 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 820 360 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 500 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 640 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 540 640 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 780 0 0 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 920 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 290 920 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 460 920 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 300 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 700 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 780 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 880 210 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 120 490 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 120 990 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 300 990 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 500 990 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 70 950 0 1 {name=n2s_n18 lab=VCLK1}
C {n2s_lab.sym} 550 670 0 0 {name=n2s_n19 lab=VCLK3}
C {n2s_lab.sym} 450 950 0 1 {name=n2s_n20 lab=VCLK3}
C {n2s_lab.sym} 940 180 0 0 {name=n2s_n21 lab=VCLK3}
C {n2s_lab.sym} 360 110 0 0 {name=n2s_n22 lab=net23}
C {n2s_lab.sym} 300 150 0 1 {name=n2s_n23 lab=net41}
C {n2s_lab.sym} 120 780 0 0 {name=n2s_n24 lab=net13}
C {n2s_lab.sym} 700 290 0 0 {name=n2s_n25 lab=net37}
C {n2s_lab.sym} 220 290 0 0 {name=n2s_n26 lab=net40}
C {n2s_lab.sym} 400 430 0 0 {name=n2s_n27 lab=net16}
C {n2s_lab_below.sym} 500 750 0 0 {name=n2s_n28 lab=net25}
C {n2s_note_net.sym} 125 596 0 0 {name=n2s_t29 txt=net48}
C {n2s_note_net.sym} 125 876 0 0 {name=n2s_t30 txt=net49}
