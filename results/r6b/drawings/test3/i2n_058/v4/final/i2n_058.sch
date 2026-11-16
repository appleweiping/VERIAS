v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 180 {}
N 430 320 510 320 {}
N 280 180 280 190 {}
N 430 320 430 330 {}
N 350 320 430 320 {}
N 280 180 350 180 {}
N 350 180 350 320 {}
N 350 320 350 330 {}
N 280 250 280 310 {}
N 30 310 280 310 {}
N 30 260 30 310 {}
N 30 260 40 260 {}
N 280 310 280 330 {}
N 230 110 240 110 {}
N 230 110 230 240 {}
N 160 240 230 240 {}
N 10 220 40 220 {}
N 280 70 280 80 {}
N 430 390 430 400 {}
N 350 390 350 400 {}
N 280 390 280 400 {}
C {n2s_ipin.sym} 10 220 0 0 {name=n2s_p6 lab=Vref sim_pinnumber=1}
C {n2s_opin.sym} 510 320 0 1 {name=n2s_p5 lab=Vout sim_pinnumber=2}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_pmos3__t1.sym} 240 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_SE.sym} 40 190 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v__t1.sym} 270 190 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 270 330 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 340 330 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_isrc__t1.sym} 410 330 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_gnd.sym} 280 400 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 350 400 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 430 400 0 0 {name=n2s_r4 lab=0}
C {n2s_lab.sym} 280 310 0 0 {name=n2s_n7 lab=net2}
C {n2s_note_net.sym} 184 227 0 0 {name=n2s_t8 txt=net1}
