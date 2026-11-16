v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 380 760 400 {}
N 600 70 600 80 {}
N 280 70 600 70 {}
N 280 70 280 80 {}
N 240 70 280 70 {}
N 760 150 840 150 {}
N 760 140 760 150 {}
N 600 150 760 150 {}
N 600 210 600 260 {}
N 600 150 600 210 {}
N 600 140 600 150 {}
N 280 210 280 260 {}
N 280 150 280 210 {}
N 280 140 280 150 {}
N 120 150 280 150 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 440 210 540 210 {}
N 340 210 440 210 {}
N 440 110 440 210 {}
N 440 110 560 110 {}
N 320 110 440 110 {}
N 440 390 440 400 {}
N 440 390 600 390 {}
N 600 320 600 390 {}
N 280 390 440 390 {}
N 280 320 280 390 {}
N 40 430 400 430 {}
N 640 290 840 290 {}
N 40 290 240 290 {}
N 800 430 840 430 {}
N 760 460 760 470 {}
N 440 460 440 470 {}
N 760 70 760 80 {}
N 120 70 120 80 {}
N 40 110 80 110 {}
N 800 110 810 110 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 470 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 290 0 1 {name=n2s_p9 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p10 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 840 150 0 1 {name=n2s_p11 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p12 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 430 0 0 {name=n2s_p6 lab=VB2 sim_pinnumber=8}
C {n2s_ipin.sym} 240 70 0 0 {name=n2s_p5 lab=IB1 sim_pinnumber=9}
C {n2s_ipin.sym} 840 430 0 1 {name=n2s_p7 lab=VCM1 sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 80 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 80 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 280 200 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 540 200 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 240 260 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 640 260 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 400 400 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 400 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 760 470 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 810 110 0 0 {name=n2s_n13 lab=VB1}
C {n2s_lab.sym} 440 390 0 0 {name=n2s_n14 lab=net32}
C {n2s_lab.sym} 760 380 0 0 {name=n2s_n15 lab=IB1}
C {n2s_note_net.sym} 366 97 0 0 {name=n2s_t16 txt=net36}
