v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 220 110 {}
N 220 10 220 110 {}
N 220 10 1270 10 {}
N 1270 10 1270 150 {}
N 1240 150 1270 150 {}
N 1240 150 1240 220 {}
N 1240 140 1240 150 {}
N 230 110 400 110 {}
N 230 110 230 290 {}
N 220 290 230 290 {}
N 120 290 220 290 {}
N 120 280 120 290 {}
N 220 290 220 530 {}
N 220 530 400 530 {}
N 120 620 120 640 {}
N 120 620 220 620 {}
N 220 530 220 620 {}
N 850 390 860 390 {}
N 660 320 670 320 {}
N 660 320 660 670 {}
N 640 670 660 670 {}
N 670 250 670 320 {}
N 670 250 680 250 {}
N 640 250 670 250 {}
N 850 320 850 390 {}
N 670 320 850 320 {}
N 920 280 920 300 {}
N 850 300 920 300 {}
N 850 300 850 320 {}
N 840 390 850 390 {}
N 840 390 840 470 {}
N 840 470 950 470 {}
N 950 470 950 620 {}
N 920 620 950 620 {}
N 920 620 920 640 {}
N 750 110 880 110 {}
N 750 110 750 300 {}
N 600 300 750 300 {}
N 600 290 600 300 {}
N 600 280 600 290 {}
N 440 290 600 290 {}
N 440 140 440 290 {}
N 440 290 440 360 {}
N 1130 110 1200 110 {}
N 1130 110 1130 530 {}
N 1130 530 1200 530 {}
N 990 530 1130 530 {}
N 990 390 990 530 {}
N 980 390 990 390 {}
N 920 490 920 500 {}
N 810 490 920 490 {}
N 920 140 920 160 {}
N 770 160 920 160 {}
N 770 160 770 490 {}
N 770 490 810 490 {}
N 810 670 880 670 {}
N 810 490 810 670 {}
N 120 140 120 150 {}
N 80 150 120 150 {}
N 80 150 80 490 {}
N 120 490 120 500 {}
N 80 490 120 490 {}
N 70 670 80 670 {}
N 70 490 70 670 {}
N 70 490 80 490 {}
N 440 620 440 640 {}
N 600 620 600 640 {}
N 440 620 600 620 {}
N 440 560 440 620 {}
N 1240 280 1240 500 {}
N 600 140 600 210 {}
N 600 210 600 220 {}
N 590 250 600 250 {}
N 590 210 590 250 {}
N 590 210 600 210 {}
N 440 420 440 500 {}
N 520 90 550 90 {}
N 550 90 550 110 {}
N 550 110 560 110 {}
N 840 250 880 250 {}
N 920 700 920 710 {}
N 600 700 600 710 {}
N 440 700 440 710 {}
N 120 700 120 710 {}
N 1240 560 1240 570 {}
N 920 560 920 570 {}
N 120 560 120 570 {}
N 900 420 900 430 {}
N 900 350 900 360 {}
N 920 210 920 220 {}
N 120 210 120 220 {}
N 1240 70 1240 80 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 480 670 490 670 {}
N 870 530 880 530 {}
N 160 530 170 530 {}
N 480 390 490 390 {}
N 1190 250 1200 250 {}
N 160 250 170 250 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 900 430 0 0 {name=n2s_p9 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 680 250 0 1 {name=n2s_p17 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 90 0 0 {name=n2s_p24 lab=VCONT1 sim_pinnumber=4}
C {n2s_iopin.sym} 840 250 0 0 {name=n2s_p18 lab=VCLK1 sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M16 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M18 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1200 80 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 220 0 1 {name=M17 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 640 220 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 220 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1200 220 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {INVERTER.sym} 860 360 0 0 {name=XI4}
C {n2s_nmos3.sym} 160 500 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1200 500 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 640 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 640 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 640 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 640 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 920 210 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 900 350 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 120 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 1240 570 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 120 710 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 440 710 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 600 710 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 920 710 0 0 {name=n2s_r16 lab=VSS}
C {n2s_lab.sym} 170 250 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 1190 250 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 490 390 0 0 {name=n2s_n21 lab=VCLK1}
C {n2s_lab.sym} 170 530 0 0 {name=n2s_n22 lab=VCLK1}
C {n2s_lab.sym} 870 530 0 0 {name=n2s_n23 lab=VCLK1}
C {n2s_lab.sym} 490 670 0 0 {name=n2s_n25 lab=VCONT1}
C {n2s_note.sym} 72 782 0 0 {name=n2s_t26 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 440 290 0 0 {name=n2s_n27 lab=net041}
C {n2s_lab.sym} 220 290 0 0 {name=n2s_n28 lab=net09}
C {n2s_lab.sym} 1130 530 0 0 {name=n2s_n29 lab=net028}
C {n2s_lab.sym} 1240 150 0 0 {name=n2s_n30 lab=net029}
C {n2s_lab.sym} 80 490 0 0 {name=n2s_n31 lab=net030}
C {n2s_lab.sym} 600 210 0 0 {name=n2s_n32 lab=net031}
C {n2s_lab.sym} 810 490 0 0 {name=n2s_n33 lab=net038}
C {n2s_lab.sym} 440 620 0 0 {name=n2s_n34 lab=net044}
C {n2s_note_net.sym} 1245 386 0 0 {name=n2s_t35 txt=net054}
C {n2s_note_net.sym} 445 456 0 0 {name=n2s_t36 txt=net045}
