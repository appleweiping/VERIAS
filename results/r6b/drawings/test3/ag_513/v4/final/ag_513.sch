v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 520 250 520 {}
N 120 220 250 220 {}
N 480 450 510 450 {}
N 440 450 480 450 {}
N 440 450 440 490 {}
N 480 150 510 150 {}
N 440 150 480 150 {}
N 440 150 440 190 {}
N 310 220 400 220 {}
N 310 520 400 520 {}
N 40 590 120 590 {}
N 120 580 120 590 {}
N 40 290 120 290 {}
N 120 280 120 290 {}
N 40 550 80 550 {}
N 40 250 80 250 {}
N 440 550 440 560 {}
N 440 250 440 260 {}
C {n2s_vdd_pin.sym} 480 90 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 260 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 510 150 0 1 {name=n2s_p9 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 510 450 0 1 {name=n2s_p10 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p7 lab=VLO1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 550 0 0 {name=n2s_p8 lab=VLO2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p5 lab=VBB1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 590 0 0 {name=n2s_p6 lab=VBB2 sim_pinnumber=8}
C {n2s_ind_v_fv__t1.sym} 490 90 0 1 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 310 210 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 400 190 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v_fv__t1.sym} 470 390 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 520 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 250 510 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 400 490 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 480 390 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 440 560 0 0 {name=n2s_r4 lab=VSS}
C {n2s_note_net.sym} 171 207 0 0 {name=n2s_t11 txt=net12}
C {n2s_note_net.sym} 174 507 0 0 {name=n2s_t12 txt=net9}
C {n2s_note_net.sym} 341 507 0 0 {name=n2s_t13 txt=net10}
C {n2s_note_net.sym} 341 207 0 0 {name=n2s_t14 txt=net11}
