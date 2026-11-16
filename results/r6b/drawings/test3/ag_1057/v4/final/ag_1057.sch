v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 450 240 460 240 {}
N 460 240 460 300 {}
N 380 300 460 300 {}
N 380 300 380 370 {}
N 300 370 380 370 {}
N 440 240 450 240 {}
N 820 190 910 190 {}
N 910 170 910 190 {}
N 910 110 920 110 {}
N 910 110 910 170 {}
N 820 140 820 160 {}
N 820 160 820 190 {}
N 910 170 1000 170 {}
N 1000 110 1000 170 {}
N 1000 110 1030 110 {}
N 450 220 450 240 {}
N 450 220 620 220 {}
N 620 200 620 220 {}
N 620 200 680 200 {}
N 680 200 680 210 {}
N 820 190 820 210 {}
N 680 160 680 200 {}
N 680 160 820 160 {}
N 680 140 680 160 {}
N 620 240 640 240 {}
N 620 240 620 370 {}
N 620 370 780 370 {}
N 260 160 260 190 {}
N 260 160 400 160 {}
N 260 140 260 160 {}
N 400 200 400 210 {}
N 400 160 400 200 {}
N 470 240 620 240 {}
N 470 200 470 240 {}
N 400 200 470 200 {}
N 160 110 170 110 {}
N 170 110 170 170 {}
N 170 190 260 190 {}
N 170 170 170 190 {}
N 50 110 80 110 {}
N 80 110 80 170 {}
N 80 170 170 170 {}
N 260 190 260 210 {}
N 400 140 400 160 {}
N 240 370 260 370 {}
N 820 370 840 370 {}
N 800 240 820 240 {}
N 260 240 280 240 {}
N 540 460 820 460 {}
N 820 400 820 460 {}
N 540 460 540 470 {}
N 260 460 540 460 {}
N 260 400 260 460 {}
N 120 140 120 150 {}
N 120 150 120 470 {}
N 120 150 190 150 {}
N 190 110 190 150 {}
N 190 110 220 110 {}
N 960 150 960 470 {}
N 960 140 960 150 {}
N 890 150 960 150 {}
N 890 110 890 150 {}
N 860 110 890 110 {}
N 680 270 680 320 {}
N 540 320 680 320 {}
N 540 320 540 330 {}
N 540 330 540 340 {}
N 400 330 540 330 {}
N 400 270 400 330 {}
N 600 90 610 90 {}
N 610 90 610 110 {}
N 440 110 610 110 {}
N 610 110 640 110 {}
N 260 270 260 340 {}
N 820 270 820 340 {}
N 180 240 220 240 {}
N 860 240 900 240 {}
N 460 500 500 500 {}
N 460 370 500 370 {}
N 40 500 80 500 {}
N 960 530 960 540 {}
N 540 530 540 540 {}
N 120 530 120 540 {}
N 540 400 540 410 {}
N 960 70 960 80 {}
N 820 70 820 80 {}
N 680 70 680 80 {}
N 400 70 400 80 {}
N 260 70 260 80 {}
N 120 70 120 80 {}
N 1000 500 1010 500 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 540 410 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 900 240 0 1 {name=n2s_p12 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 180 240 0 0 {name=n2s_p13 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 240 370 0 0 {name=n2s_p14 lab=VIN3 sim_pinnumber=5}
C {n2s_opin.sym} 50 110 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=6}
C {n2s_opin.sym} 1030 110 0 1 {name=n2s_p16 lab=VOUT2 sim_pinnumber=7}
C {n2s_ipin.sym} 600 90 0 0 {name=n2s_p11 lab=VCLK1 sim_pinnumber=8}
C {n2s_ipin.sym} 40 500 0 0 {name=n2s_p17 lab=VCLK2 sim_pinnumber=9}
C {n2s_ipin.sym} 460 370 0 0 {name=n2s_p18 lab=VCLK3 sim_pinnumber=10}
C {n2s_ipin.sym} 460 500 0 0 {name=n2s_p19 lab=VCLK4 sim_pinnumber=11}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 80 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 80 0 1 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 640 80 0 0 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 860 80 0 1 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 920 80 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos4__t1.sym} 220 210 0 0 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos_bs3__t1.sym} 440 210 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 640 210 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos4__t1.sym} 860 210 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 300 340 0 1 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 500 340 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos4__t1.sym} 780 340 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 80 470 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 470 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1000 470 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 260 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 400 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 680 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 820 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 960 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 120 540 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 540 540 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 960 540 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 1010 500 0 0 {name=n2s_n20 lab=VCLK2}
C {n2s_lab.sym} 540 330 0 1 {name=n2s_n21 lab=net23}
C {n2s_lab.sym} 540 460 0 0 {name=n2s_n22 lab=net11}
C {n2s_lab.sym} 960 150 0 0 {name=n2s_n23 lab=net21}
C {n2s_lab.sym} 120 150 0 1 {name=n2s_n24 lab=net35}
C {n2s_lab.sym} 280 240 0 0 {name=n2s_n25 lab=VIN3}
C {n2s_lab.sym} 800 240 0 1 {name=n2s_n26 lab=VIN3}
C {n2s_lab.sym} 840 370 0 0 {name=n2s_n27 lab=VIN3}
C {n2s_note_net.sym} 825 301 0 0 {name=n2s_t28 txt=net41}
C {n2s_note_net.sym} 265 301 0 0 {name=n2s_t29 txt=net42}
