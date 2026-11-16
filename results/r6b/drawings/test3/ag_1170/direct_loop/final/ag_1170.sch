v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1180 250 1190 250 {}
N 670 250 680 250 {}
N 1020 310 1120 310 {}
N 900 310 1020 310 {}
N 840 190 960 190 {}
N 740 190 840 190 {}
N 1120 310 1120 340 {}
N 1120 160 1120 310 {}
N 1020 310 1020 340 {}
N 1020 160 1020 310 {}
N 840 190 840 340 {}
N 840 160 840 190 {}
N 740 190 740 340 {}
N 740 160 740 190 {}
N 1160 370 1180 370 {}
N 1180 250 1180 370 {}
N 1180 130 1180 250 {}
N 1160 130 1180 130 {}
N 960 370 980 370 {}
N 960 270 960 370 {}
N 960 230 960 270 {}
N 960 190 960 230 {}
N 960 130 960 190 {}
N 960 130 980 130 {}
N 880 370 900 370 {}
N 900 310 900 370 {}
N 900 270 900 310 {}
N 900 230 900 270 {}
N 900 130 900 230 {}
N 880 130 900 130 {}
N 680 370 700 370 {}
N 680 250 680 370 {}
N 680 130 680 250 {}
N 680 130 700 130 {}
N 520 250 530 250 {}
N 10 250 20 250 {}
N 360 310 460 310 {}
N 240 310 360 310 {}
N 180 190 300 190 {}
N 80 190 180 190 {}
N 460 310 460 340 {}
N 460 160 460 310 {}
N 360 310 360 340 {}
N 360 160 360 310 {}
N 180 190 180 340 {}
N 180 160 180 190 {}
N 80 190 80 340 {}
N 80 160 80 190 {}
N 500 370 520 370 {}
N 520 250 520 370 {}
N 520 130 520 250 {}
N 500 130 520 130 {}
N 300 370 320 370 {}
N 300 270 300 370 {}
N 300 230 300 270 {}
N 300 190 300 230 {}
N 300 130 300 190 {}
N 300 130 320 130 {}
N 220 370 240 370 {}
N 240 310 240 370 {}
N 240 270 240 310 {}
N 240 230 240 270 {}
N 240 130 240 230 {}
N 220 130 240 130 {}
N 20 370 40 370 {}
N 20 250 20 370 {}
N 20 130 20 250 {}
N 20 130 40 130 {}
N 10 440 30 440 {}
N 10 60 30 60 {}
C {n2s_vdd_pin.sym} 80 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 400 0 0 {name=n2s_p9 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 670 250 0 0 {name=n2s_p23 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 1190 250 0 1 {name=n2s_p24 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 530 250 0 1 {name=n2s_p22 lab=VOUT3 sim_pinnumber=5}
C {n2s_iopin.sym} 10 250 0 0 {name=n2s_p21 lab=VOUT4 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 40 100 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 100 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 100 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 100 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 40 340 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 340 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 340 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 340 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_h__t1.sym} 300 220 0 1 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 240 260 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 700 100 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 880 100 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 980 100 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1160 100 0 1 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 700 340 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 880 340 0 1 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 980 340 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1160 340 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_h__t1.sym} 960 220 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 900 260 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 180 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 360 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 740 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 840 100 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 1020 100 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 1120 100 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 180 400 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 360 400 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 460 400 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 740 400 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 840 400 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 1020 400 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 1120 400 0 0 {name=n2s_r16 lab=VSS}
C {n2s_vdd.sym} 30 60 0 0 {name=n2s_r17 lab=VDD}
C {n2s_gnd_named.sym} 30 440 0 0 {name=n2s_r18 lab=VSS}
C {n2s_lab.sym} 10 60 0 0 {name=n2s_n19 lab=VDD}
C {n2s_lab.sym} 10 440 0 0 {name=n2s_n20 lab=VSS}
C {n2s_lab.sym} 80 250 0 0 {name=n2s_n25 lab=VOUT1}
C {n2s_lab.sym} 360 250 0 0 {name=n2s_n26 lab=VOUT2}
C {n2s_lab.sym} 740 250 0 0 {name=n2s_n27 lab=VOUT3}
C {n2s_lab.sym} 1020 250 0 0 {name=n2s_n28 lab=VOUT4}
