v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 800 330 800 380 {}
N 800 300 800 330 {}
N 860 300 860 330 {}
N 800 330 860 330 {}
N 620 330 800 330 {}
N 620 300 620 330 {}
N 280 330 280 380 {}
N 280 300 280 330 {}
N 460 300 460 330 {}
N 280 330 460 330 {}
N 220 330 280 330 {}
N 220 300 220 330 {}
N 750 410 760 410 {}
N 730 270 760 270 {}
N 320 410 330 410 {}
N 320 270 350 270 {}
N 530 460 540 460 {}
N 540 270 540 460 {}
N 540 270 580 270 {}
N 500 270 540 270 {}
N 900 270 920 270 {}
N 160 270 180 270 {}
N 1000 150 1000 380 {}
N 1000 150 1040 150 {}
N 860 150 1000 150 {}
N 680 150 860 150 {}
N 460 150 680 150 {}
N 460 150 460 240 {}
N 860 150 860 240 {}
N 860 120 860 150 {}
N 400 150 400 180 {}
N 620 180 620 240 {}
N 400 180 620 180 {}
N 220 180 400 180 {}
N 80 150 80 380 {}
N 40 150 80 150 {}
N 80 150 220 150 {}
N 220 180 220 240 {}
N 220 150 220 180 {}
N 220 120 220 150 {}
N 530 60 540 60 {}
N 540 60 540 90 {}
N 680 90 820 90 {}
N 540 90 680 90 {}
N 400 90 540 90 {}
N 260 90 400 90 {}
N 1000 440 1000 450 {}
N 800 440 800 450 {}
N 280 440 280 450 {}
N 80 440 80 450 {}
N 800 230 800 240 {}
N 280 230 280 240 {}
N 860 50 860 60 {}
N 220 50 220 60 {}
C {n2s_vdd_pin.sym} 220 50 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 80 450 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p10 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 1040 150 0 1 {name=n2s_p11 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 530 60 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=5}
C {n2s_ipin.sym} 160 270 0 0 {name=n2s_p12 lab=VRF1 sim_pinnumber=6}
C {n2s_ipin.sym} 530 460 0 0 {name=n2s_p13 lab=VRF2 sim_pinnumber=7}
C {n2s_ipin.sym} 350 270 0 1 {name=n2s_p14 lab=VLO1 sim_pinnumber=8}
C {n2s_ipin.sym} 730 270 0 0 {name=n2s_p15 lab=VLO2 sim_pinnumber=9}
C {n2s_pmos3__t1.sym} 260 60 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 820 60 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 390 90 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 670 90 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 240 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 240 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 240 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 240 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 760 240 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 900 240 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 70 380 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 320 380 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 760 380 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 1010 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 860 50 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 280 230 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 800 230 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 280 450 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 800 450 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 1000 450 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 330 410 0 0 {name=n2s_n16 lab=VLO1}
C {n2s_lab.sym} 750 410 0 1 {name=n2s_n17 lab=VLO2}
C {n2s_lab.sym} 920 270 0 0 {name=n2s_n18 lab=VRF1}
C {n2s_lab.sym} 360 330 0 0 {name=n2s_n19 lab=net10}
C {n2s_lab.sym} 720 330 0 1 {name=n2s_n20 lab=net24}
