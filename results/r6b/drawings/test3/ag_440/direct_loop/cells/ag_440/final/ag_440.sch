v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 430 240 430 270 {}
N 500 290 500 350 {}
N 460 350 500 350 {}
N 500 290 600 290 {}
N 460 290 500 290 {}
N 340 290 400 290 {}
N 340 350 400 350 {}
N 340 290 340 350 {}
N 340 260 340 290 {}
N 220 260 340 260 {}
N 460 170 600 170 {}
N 250 170 280 170 {}
N 250 170 250 240 {}
N 220 240 250 240 {}
N 710 230 710 340 {}
N 710 230 760 230 {}
N 640 230 710 230 {}
N 640 320 640 340 {}
N 640 230 640 260 {}
N 640 200 640 230 {}
N 640 120 640 140 {}
N 560 370 600 370 {}
N 560 90 600 90 {}
N 10 270 40 270 {}
N 10 230 40 230 {}
C {n2s_vdd_pin.sym} 640 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 640 400 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 560 370 0 0 {name=n2s_p13 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 560 90 0 0 {name=n2s_p12 lab=VB2 sim_pinnumber=4}
C {n2s_iopin.sym} 760 230 0 1 {name=n2s_p14 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 10 230 0 0 {name=n2s_p10 lab=LOGICA1 sim_pinnumber=6}
C {n2s_iopin.sym} 10 270 0 0 {name=n2s_p11 lab=LOGICB1 sim_pinnumber=7}
C {PFD.sym} 40 200 0 0 {name=XI0}
C {INVERTER.sym} 280 140 0 0 {name=XI1}
C {n2s_pmos3__t1.sym} 600 60 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 600 140 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 260 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 340 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h_fv__t1.sym} 400 270 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_p3_h__t1.sym} 400 330 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 700 340 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 710 400 0 0 {name=n2s_r3 lab=VSS}
C {n2s_vdd.sym} 320 140 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 320 200 0 0 {name=n2s_r5 lab=VSS}
C {n2s_vdd.sym} 80 200 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 80 300 0 0 {name=n2s_r7 lab=VSS}
C {n2s_vdd.sym} 430 240 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 430 370 0 0 {name=n2s_r9 lab=VSS}
