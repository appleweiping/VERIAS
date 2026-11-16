v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 430 280 430 {}
N 280 430 560 430 {}
N 560 420 560 430 {}
N 280 420 280 430 {}
N 560 140 560 210 {}
N 560 210 560 220 {}
N 720 210 720 220 {}
N 720 210 780 210 {}
N 560 210 720 210 {}
N 120 210 280 210 {}
N 280 140 280 210 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 60 210 120 210 {}
N 600 390 690 390 {}
N 150 390 240 390 {}
N 560 280 560 360 {}
N 280 280 280 360 {}
N 750 390 790 390 {}
N 50 390 90 390 {}
N 480 250 520 250 {}
N 320 250 360 250 {}
N 720 280 720 290 {}
N 120 280 120 290 {}
N 560 70 560 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 390 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 790 390 0 1 {name=n2s_p9 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 360 250 0 1 {name=n2s_p6 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 480 250 0 0 {name=n2s_p7 lab=VB2 sim_pinnumber=6}
C {n2s_opin.sym} 60 210 0 0 {name=n2s_p10 lab=VOUT1 sim_pinnumber=7}
C {n2s_opin.sym} 780 210 0 1 {name=n2s_p11 lab=VOUT2 sim_pinnumber=8}
C {n2s_iopin.sym} 50 430 0 0 {name=n2s_p5 lab=IB1 sim_pinnumber=9}
C {n2s_res_v__t1.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 570 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 110 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 320 220 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 520 220 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v_fv__t1.sym} 730 220 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 90 380 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 240 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 600 360 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 690 380 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 560 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 720 290 0 0 {name=n2s_r4 lab=VSS}
C {n2s_note_net.sym} 181 377 0 0 {name=n2s_t12 txt=net07}
C {n2s_note_net.sym} 631 377 0 0 {name=n2s_t13 txt=net08}
C {n2s_note_net.sym} 285 316 0 0 {name=n2s_t14 txt=net010}
C {n2s_note_net.sym} 565 316 0 0 {name=n2s_t15 txt=net09}
