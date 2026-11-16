v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 580 390 750 390 {}
N 560 390 580 390 {}
N 580 270 580 390 {}
N 560 270 580 270 {}
N 180 390 200 390 {}
N 10 390 180 390 {}
N 180 270 180 390 {}
N 180 270 200 270 {}
N 380 270 380 350 {}
N 380 270 420 270 {}
N 340 270 380 270 {}
N 660 270 720 270 {}
N 10 270 100 270 {}
N 520 300 520 360 {}
N 520 300 620 300 {}
N 460 300 520 300 {}
N 240 300 240 360 {}
N 240 300 300 300 {}
N 140 300 240 300 {}
N 300 180 620 180 {}
N 300 180 300 240 {}
N 700 120 700 160 {}
N 700 120 750 120 {}
N 620 120 700 120 {}
N 560 120 620 120 {}
N 620 180 620 240 {}
N 620 120 620 180 {}
N 620 100 620 120 {}
N 460 150 460 240 {}
N 140 150 460 150 {}
N 60 120 60 160 {}
N 140 120 200 120 {}
N 60 120 140 120 {}
N 10 120 60 120 {}
N 140 150 140 240 {}
N 140 120 140 150 {}
N 140 100 140 120 {}
N 380 120 500 120 {}
N 260 120 380 120 {}
N 360 95 380 95 {}
N 380 95 380 120 {}
N 380 70 380 95 {}
N 380 70 580 70 {}
N 180 70 380 70 {}
C {n2s_vdd_pin.sym} 140 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 240 420 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 10 120 0 0 {name=n2s_p9 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 750 120 0 1 {name=n2s_p10 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 360 95 0 0 {name=n2s_p11 lab=IB1 sim_pinnumber=5}
C {n2s_iopin.sym} 10 270 0 0 {name=n2s_p12 lab=VRF1 sim_pinnumber=6}
C {n2s_iopin.sym} 380 350 0 0 {name=n2s_p13 lab=VRF2 sim_pinnumber=7}
C {n2s_iopin.sym} 10 390 0 0 {name=n2s_p14 lab=VLO1 sim_pinnumber=8}
C {n2s_iopin.sym} 750 390 0 1 {name=n2s_p15 lab=VLO2 sim_pinnumber=9}
C {n2s_pmos3__t1.sym} 180 40 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 40 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 260 110 0 1 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 500 110 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 50 160 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 690 160 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 100 240 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 200 240 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 240 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 240 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 240 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 660 240 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 200 360 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 360 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 620 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 240 240 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 520 240 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 520 420 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 60 220 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 700 220 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 720 270 0 0 {name=n2s_n16 lab=VRF1}
