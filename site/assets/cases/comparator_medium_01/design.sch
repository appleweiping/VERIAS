v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 650 80 650 90 {lab=VDD}
N 870 80 870 90 {lab=VDD}
N 260 80 260 90 {lab=VDD}
N 490 80 490 90 {lab=VDD}
N 650 270 650 280 {lab=VSS}
N 930 270 930 280 {lab=VSS}
N 550 270 550 280 {lab=VSS}
N 870 270 870 280 {lab=VSS}
N 410 270 410 280 {lab=VSS}
N 740 200 740 210 {lab=VSS}
N 260 200 260 210 {lab=VSS}
N 140 240 150 240 {lab=Vsense}
N 820 240 820 290 {lab=RST_1}
N 820 240 830 240 {lab=RST_1}
N 600 120 610 120 {lab=RST_2}
N 600 70 600 120 {lab=RST_2}
N 360 240 370 240 {lab=RST_4}
N 360 240 360 290 {lab=RST_4}
N 190 280 190 300 {lab=Vramp}
N 190 270 190 280 {lab=Vramp}
N 190 280 200 280 {lab=Vramp}
N 200 240 200 280 {lab=Vramp}
N 190 240 200 240 {lab=Vramp}
N 340 70 340 120 {lab=RST_3}
N 300 120 340 120 {lab=RST_3}
N 930 190 930 200 {lab=Vout}
N 930 190 950 190 {lab=Vout}
N 870 200 930 200 {lab=Vout}
N 930 200 930 210 {lab=Vout}
N 870 200 870 210 {lab=Vout}
N 870 150 870 200 {lab=Vout}
N 740 270 740 280 {lab=net6}
N 680 280 740 280 {lab=net6}
N 680 200 680 280 {lab=net6}
N 650 200 650 210 {lab=net6}
N 650 200 680 200 {lab=net6}
N 650 150 650 200 {lab=net6}
N 690 120 830 120 {lab=net6}
N 690 120 690 200 {lab=net6}
N 680 200 690 200 {lab=net6}
N 550 200 590 200 {lab=net9}
N 590 200 590 240 {lab=net9}
N 590 240 610 240 {lab=net9}
N 550 190 550 200 {lab=net9}
N 490 190 550 190 {lab=net9}
N 550 200 550 210 {lab=net9}
N 490 150 490 190 {lab=net9}
N 490 190 490 200 {lab=net9}
N 410 200 490 200 {lab=net9}
N 410 200 410 210 {lab=net9}
N 260 270 260 280 {lab=net5}
N 260 280 290 280 {lab=net5}
N 290 160 290 280 {lab=net5}
N 190 170 190 210 {lab=net5}
N 190 170 260 170 {lab=net5}
N 260 160 260 170 {lab=net5}
N 260 160 290 160 {lab=net5}
N 260 150 260 160 {lab=net5}
N 350 120 450 120 {lab=net5}
N 350 120 350 160 {lab=net5}
N 290 160 350 160 {lab=net5}
C {n2s_iopin.sym} 820 290 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 600 70 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 340 70 0 0 {name=n2s_p3 lab=RST_3}
C {n2s_iopin.sym} 360 290 0 0 {name=n2s_p4 lab=RST_4}
C {n2s_iopin.sym} 950 190 0 1 {name=n2s_p5 lab=Vout}
C {n2s_iopin.sym} 190 300 0 0 {name=n2s_p6 lab=Vramp}
C {n2s_iopin.sym} 140 240 0 0 {name=n2s_p7 lab=Vsense}
C {n2s_iopin.sym} 110 70 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos3.sym} 610 210 0 0 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_nmos3.sym} 830 210 0 0 {name=Mg disp=Mg model=nmos body=VSS}
C {n2s_pmos3.sym} 610 90 0 0 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_nmos3.sym} 370 210 0 0 {name=M4 disp=M4 model=nmos body=VSS}
C {n2s_pmos3.sym} 830 90 0 0 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 300 90 0 1 {name=M2 disp=M2 model=pmos body=VDD}
C {n2s_nmos4.sym} 150 210 0 0 {name=Mcomp disp=Mcomp model=nmos}
C {n2s_pmos3.sym} 450 90 0 0 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_cap_v.sym} 730 210 0 0 {name=C3 disp=C3 value=""}
C {n2s_cap_v.sym} 250 210 0 0 {name=C1 disp=C1 value=""}
C {n2s_cap_v.sym} 920 210 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 540 210 0 0 {name=C2 disp=C2 value=""}
C {n2s_gnd.sym} 650 280 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 870 280 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 650 80 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 410 280 0 0 {name=n2s_g12 lab=VSS}
C {n2s_vdd.sym} 870 80 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 260 80 0 0 {name=n2s_v14 lab=VDD}
C {n2s_vdd.sym} 490 80 0 0 {name=n2s_v15 lab=VDD}
C {n2s_gnd.sym} 740 200 2 0 {name=n2s_g16 lab=VSS}
C {n2s_gnd.sym} 260 200 2 0 {name=n2s_g17 lab=VSS}
C {n2s_gnd.sym} 930 280 0 0 {name=n2s_g18 lab=VSS}
C {n2s_gnd.sym} 550 280 0 0 {name=n2s_g19 lab=VSS}
