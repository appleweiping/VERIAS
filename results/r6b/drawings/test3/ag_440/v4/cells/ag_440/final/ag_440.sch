v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -10 110 550 110 {}
N 340 340 340 380 {}
N 340 340 460 340 {}
N 460 340 460 380 {}
N 230 340 340 340 {}
N 230 280 230 340 {}
N 210 280 230 280 {}
N -10 510 550 510 {}
N 520 410 550 410 {}
N 520 410 520 460 {}
N 460 460 520 460 {}
N 340 460 460 460 {}
N 340 440 340 460 {}
N 460 440 460 460 {}
N 710 370 790 370 {}
N 590 370 710 370 {}
N 710 370 710 380 {}
N 590 290 590 370 {}
N 590 370 590 380 {}
N 430 260 550 260 {}
N 590 140 590 230 {}
N 210 260 250 260 {}
N 590 440 590 480 {}
N -10 290 30 290 {}
N -10 250 30 250 {}
N 280 410 280 420 {}
N 280 410 300 410 {}
N 400 400 400 410 {}
N 400 410 420 410 {}
N 590 540 590 550 {}
N 710 440 710 450 {}
N 290 290 290 300 {}
N 70 320 70 330 {}
N 290 220 290 230 {}
N 70 210 70 220 {}
N 590 70 590 80 {}
C {n2s_vdd_pin.sym} 590 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 70 330 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} -10 510 0 0 {name=n2s_p12 lab=VB1 sim_pinnumber=3}
C {n2s_ipin.sym} -10 110 0 0 {name=n2s_p13 lab=VB2 sim_pinnumber=4}
C {n2s_opin.sym} 790 370 0 1 {name=n2s_p14 lab=VCONT1 sim_pinnumber=5}
C {n2s_ipin.sym} -10 250 0 0 {name=n2s_p10 lab=LOGICA1 sim_pinnumber=6}
C {n2s_ipin.sym} -10 290 0 0 {name=n2s_p11 lab=LOGICB1 sim_pinnumber=7}
C {n2s_pmos3__t1.sym} 550 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {PFD.sym} 30 220 0 0 {name=XI0}
C {INVERTER.sym} 250 230 0 0 {name=XI1}
C {n2s_pmos3__t1.sym} 550 230 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 300 380 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 380 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 550 380 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 700 380 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 550 480 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 70 210 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 290 220 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 290 300 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 280 420 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 400 400 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 710 450 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 590 550 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 460 460 0 0 {name=n2s_n15 lab=net31}
C {n2s_lab.sym} 340 340 0 0 {name=n2s_n16 lab=net34}
C {n2s_note_net.sym} 476 247 0 0 {name=n2s_t17 txt=net35}
C {n2s_note_net.sym} 595 181 0 0 {name=n2s_t18 txt=net38}
C {n2s_note_net.sym} 595 456 0 0 {name=n2s_t19 txt=net37}
