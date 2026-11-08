v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1760 790 1780 790 {}
N 2550 420 2590 420 {}
N 2520 410 2520 420 {}
N 2550 410 2550 420 {}
N 2520 410 2550 410 {}
N 1780 540 1780 790 {}
N 2550 420 2550 540 {}
N 1780 540 2550 540 {}
N 1780 280 1780 540 {}
N 1760 280 1780 280 {}
N 1780 790 1780 1050 {}
N 1050 1050 1780 1050 {}
N 1050 960 1050 1050 {}
N 1050 960 1060 960 {}
N 2520 140 2520 410 {}
N -30 110 80 110 {}
N -30 110 -30 450 {}
N -30 450 60 450 {}
N 60 450 60 540 {}
N 60 540 1220 540 {}
N 1220 540 1220 960 {}
N 1180 960 1220 960 {}
N 60 450 80 450 {}
N 920 140 920 150 {}
N 1410 620 1480 620 {}
N 1410 110 1410 620 {}
N 920 150 960 150 {}
N 960 110 960 150 {}
N 960 110 1410 110 {}
N 1410 110 1480 110 {}
N 920 150 920 420 {}
N 1520 320 1520 420 {}
N 1520 320 1720 320 {}
N 1720 310 1720 320 {}
N 1840 110 2080 110 {}
N 1840 110 1840 320 {}
N 1720 320 1840 320 {}
N 1520 140 1520 320 {}
N 2120 410 2120 420 {}
N 2120 410 2160 410 {}
N 2160 410 2160 450 {}
N 2160 450 2480 450 {}
N 2120 140 2120 410 {}
N 520 410 520 420 {}
N 520 410 560 410 {}
N 560 410 560 450 {}
N 560 450 880 450 {}
N 520 140 520 410 {}
N 120 140 120 150 {}
N 120 150 120 250 {}
N 120 150 160 150 {}
N 160 110 160 150 {}
N 160 110 480 110 {}
N 1520 750 1520 760 {}
N 1520 650 1520 750 {}
N 1720 750 1720 760 {}
N 1520 750 1720 750 {}
N 1710 240 1720 240 {}
N 1710 240 1710 280 {}
N 1710 280 1720 280 {}
N 1720 240 1720 250 {}
N 1720 140 1720 240 {}
N 120 310 120 420 {}
N 1520 480 1520 590 {}
N 1440 790 1480 790 {}
N 40 280 80 280 {}
N 1100 990 1100 1000 {}
N 1720 820 1720 830 {}
N 1520 820 1520 830 {}
N 2520 480 2520 490 {}
N 2120 480 2120 490 {}
N 920 480 920 490 {}
N 520 480 520 490 {}
N 120 480 120 490 {}
N 1100 920 1100 930 {}
N 2520 70 2520 80 {}
N 2120 70 2120 80 {}
N 1720 70 1720 80 {}
N 1520 70 1520 80 {}
N 920 70 920 80 {}
N 520 70 520 80 {}
N 120 70 120 80 {}
N 1760 110 1770 110 {}
N 2070 450 2080 450 {}
N 1470 450 1480 450 {}
N 470 450 480 450 {}
N 2470 110 2480 110 {}
N 870 110 880 110 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 490 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 2590 420 0 1 {name=n2s_p17 lab=VOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 1440 790 0 0 {name=n2s_p24 lab=VCONT1 sim_pinnumber=4}
C {n2s_ipin.sym} 40 280 0 0 {name=n2s_p18 lab=VCLK1 sim_pinnumber=5}
C {n2s_pmos3.sym} 80 80 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 80 0 0 {name=M16 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M17 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1480 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1760 80 0 1 {name=M18 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 2080 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 2480 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 250 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1760 250 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 420 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 420 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 880 420 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1480 420 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2080 420 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2480 420 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1480 590 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1480 760 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1760 760 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {INVERTER.sym} 1060 930 0 0 {name=XI4}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1520 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 1720 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 2120 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 2520 70 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 520 490 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 920 490 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 2120 490 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 2520 490 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 1520 830 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 1720 830 0 0 {name=n2s_r14 lab=VSS}
C {n2s_vdd.sym} 1100 920 0 0 {name=n2s_r15 lab=VDD}
C {n2s_gnd_named.sym} 1100 1000 0 0 {name=n2s_r16 lab=VSS}
C {n2s_lab.sym} 870 110 0 0 {name=n2s_n19 lab=VCLK1}
C {n2s_lab.sym} 2470 110 0 0 {name=n2s_n20 lab=VCLK1}
C {n2s_lab.sym} 470 450 0 0 {name=n2s_n21 lab=VCLK1}
C {n2s_lab.sym} 1470 450 0 0 {name=n2s_n22 lab=VCLK1}
C {n2s_lab.sym} 2070 450 0 0 {name=n2s_n23 lab=VCLK1}
C {n2s_lab.sym} 1770 110 0 0 {name=n2s_n25 lab=VCONT1}
C {n2s_note.sym} -28 1082 0 0 {name=n2s_t26 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 1520 320 0 0 {name=n2s_n27 lab=net041}
C {n2s_lab.sym} 920 150 0 0 {name=n2s_n28 lab=net09}
C {n2s_lab.sym} 60 450 0 0 {name=n2s_n29 lab=net028}
C {n2s_lab.sym} 120 150 0 0 {name=n2s_n30 lab=net029}
C {n2s_lab.sym} 520 410 0 0 {name=n2s_n31 lab=net030}
C {n2s_lab.sym} 1720 240 0 0 {name=n2s_n32 lab=net031}
C {n2s_lab.sym} 2120 410 0 0 {name=n2s_n33 lab=net038}
C {n2s_lab.sym} 1520 750 0 0 {name=n2s_n34 lab=net044}
C {n2s_note_net.sym} 1525 531 0 0 {name=n2s_t35 txt=net045}
C {n2s_note_net.sym} 125 361 0 0 {name=n2s_t36 txt=net054}
