v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 50 710 50 {lab=VDD}
N 100 50 100 100 {lab=VDD}
N 140 50 140 130 {lab=VDD}
N 100 130 140 130 {lab=VDD}
N 290 50 290 100 {lab=VDD}
N 330 50 330 130 {lab=VDD}
N 290 130 330 130 {lab=VDD}
N 480 50 480 100 {lab=VDD}
N 520 50 520 130 {lab=VDD}
N 480 130 520 130 {lab=VDD}
N 670 50 670 100 {lab=VDD}
N 710 50 710 130 {lab=VDD}
N 670 130 710 130 {lab=VDD}
N 20 130 60 130 {lab=RST_3}
N 400 130 440 130 {lab=RST_2}
N 20 310 60 310 {lab=Vsense}
N 210 310 250 310 {lab=RST_4}
N 590 310 630 310 {lab=RST_1}
N 100 160 100 200 {lab=net5}
N 100 200 100 280 {lab=net5}
N 100 200 170 200 {lab=net5}
N 170 200 210 200 {lab=net5}
N 210 130 210 200 {lab=net5}
N 210 130 250 130 {lab=net5}
N 290 160 290 200 {lab=net9}
N 290 200 290 280 {lab=net9}
N 290 200 360 200 {lab=net9}
N 360 200 400 200 {lab=net9}
N 400 200 400 310 {lab=net9}
N 400 310 440 310 {lab=net9}
N 480 160 480 200 {lab=net6}
N 480 200 480 280 {lab=net6}
N 480 200 550 200 {lab=net6}
N 550 200 590 200 {lab=net6}
N 590 130 590 200 {lab=net6}
N 590 130 630 130 {lab=net6}
N 670 160 670 200 {lab=Vout}
N 670 200 670 280 {lab=Vout}
N 670 200 740 200 {lab=Vout}
N 740 200 810 200 {lab=Vout}
N 100 310 140 310 {lab=Vramp}
N 140 310 140 360 {lab=Vramp}
N 100 340 100 360 {lab=Vramp}
N 20 360 100 360 {lab=Vramp}
N 100 360 140 360 {lab=Vramp}
N 20 400 740 400 {lab=VSS}
N 170 260 170 400 {lab=VSS}
N 290 340 290 400 {lab=VSS}
N 290 310 330 310 {lab=VSS}
N 330 310 330 400 {lab=VSS}
N 360 260 360 400 {lab=VSS}
N 480 340 480 400 {lab=VSS}
N 480 310 520 310 {lab=VSS}
N 520 310 520 400 {lab=VSS}
N 550 260 550 400 {lab=VSS}
N 670 340 670 400 {lab=VSS}
N 670 310 710 310 {lab=VSS}
N 710 310 710 400 {lab=VSS}
N 740 260 740 400 {lab=VSS}
C {n2s_iopin.sym} 20 400 0 0 {name=n2s_p1 lab=VSS}
C {n2s_ipin.sym} 590 310 0 0 {name=n2s_p2 lab=RST_1}
C {n2s_ipin.sym} 400 130 0 0 {name=n2s_p3 lab=RST_2}
C {n2s_ipin.sym} 20 130 0 0 {name=n2s_p4 lab=RST_3}
C {n2s_ipin.sym} 210 310 0 0 {name=n2s_p5 lab=RST_4}
C {n2s_opin.sym} 810 200 0 1 {name=n2s_p6 lab=Vout}
C {n2s_ipin.sym} 20 360 0 0 {name=n2s_p7 lab=Vramp}
C {n2s_ipin.sym} 20 310 0 0 {name=n2s_p8 lab=Vsense}
C {n2s_pmos4.sym} 60 100 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_nmos4.sym} 60 280 0 0 {name=Mcomp disp=Mcomp model=nmos}
C {n2s_cap_v.sym} 180 260 2 0 {name=C1 disp=C1 value=""}
C {n2s_pmos4.sym} 250 100 0 0 {name=M3 disp=M3 model=pmos}
C {n2s_nmos4.sym} 250 280 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_cap_v.sym} 350 200 0 0 {name=C2 disp=C2 value=""}
C {n2s_pmos4.sym} 440 100 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_nmos4.sym} 440 280 0 0 {name=M5 disp=M5 model=nmos}
C {n2s_cap_v.sym} 560 260 2 0 {name=C3 disp=C3 value=""}
C {n2s_pmos4.sym} 630 100 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 630 280 0 0 {name=Mg disp=Mg model=nmos}
C {n2s_cap_v.sym} 730 200 0 0 {name=Cload disp=Cload value=""}
C {n2s_vdd.sym} 400 50 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 60 400 0 0 {name=n2s_g10 lab=VSS}
