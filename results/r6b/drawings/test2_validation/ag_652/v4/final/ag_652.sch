v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 840 110 890 110 {}
N 840 110 840 150 {}
N 800 150 840 150 {}
N 800 150 800 280 {}
N 700 280 800 280 {}
N 800 280 800 420 {}
N 800 140 800 150 {}
N 580 280 610 280 {}
N 610 280 610 320 {}
N 610 320 930 320 {}
N 930 320 930 420 {}
N 930 310 930 320 {}
N 260 310 260 410 {}
N 260 410 400 410 {}
N 400 410 540 410 {}
N 540 310 540 410 {}
N 400 410 400 420 {}
N 540 140 540 230 {}
N 630 280 640 280 {}
N 630 230 630 280 {}
N 540 230 630 230 {}
N 540 230 540 250 {}
N 630 230 640 230 {}
N 640 110 640 230 {}
N 640 110 760 110 {}
N 260 160 260 250 {}
N 260 140 260 160 {}
N 310 110 500 110 {}
N 300 110 310 110 {}
N 260 160 310 160 {}
N 310 110 310 160 {}
N 170 450 360 450 {}
N 160 450 170 450 {}
N 170 400 170 450 {}
N 120 400 170 400 {}
N 120 400 120 420 {}
N 50 420 120 420 {}
N 1040 240 1040 250 {}
N 1040 240 1120 240 {}
N 930 240 930 250 {}
N 930 240 1040 240 {}
N 930 140 930 240 {}
N 50 280 220 280 {}
N 1040 310 1040 420 {}
N 1040 480 1040 490 {}
N 930 480 930 490 {}
N 800 480 800 490 {}
N 400 480 400 490 {}
N 120 480 120 490 {}
N 930 70 930 80 {}
N 800 70 800 80 {}
N 540 70 540 80 {}
N 260 70 260 80 {}
N 750 450 760 450 {}
C {n2s_vdd_pin.sym} 260 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 490 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 280 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=3}
C {n2s_ipin.sym} 50 420 0 0 {name=n2s_p12 lab=IB1 sim_pinnumber=4}
C {n2s_opin.sym} 1120 240 0 1 {name=n2s_p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 300 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 760 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 890 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 250 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 250 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 640 270 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 920 250 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1030 250 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 160 420 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 420 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 760 420 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 920 420 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1030 420 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 540 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 800 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 930 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 400 490 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 800 490 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 930 490 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 1040 490 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 750 450 0 1 {name=n2s_n13 lab=IB1}
C {n2s_lab.sym} 260 160 0 0 {name=n2s_n14 lab=net10}
C {n2s_lab.sym} 540 230 0 0 {name=n2s_n15 lab=net11}
C {n2s_lab.sym} 800 150 0 0 {name=n2s_n16 lab=net13}
C {n2s_lab_below.sym} 930 320 0 0 {name=n2s_n17 lab=net15}
C {n2s_lab.sym} 400 410 0 0 {name=n2s_n18 lab=net9}
C {n2s_note_net.sym} 1045 361 0 0 {name=n2s_t19 txt=net24}
