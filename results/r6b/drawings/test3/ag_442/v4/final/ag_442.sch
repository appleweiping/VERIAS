v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 110 230 150 {}
N 230 150 280 150 {}
N 280 140 280 150 {}
N 280 150 280 180 {}
N 320 110 400 110 {}
N 320 110 320 180 {}
N 280 180 320 180 {}
N 280 180 280 220 {}
N 230 110 240 110 {}
N 160 110 230 110 {}
N 440 140 440 150 {}
N 440 150 440 360 {}
N 440 150 510 150 {}
N 170 250 240 250 {}
N 160 250 170 250 {}
N 170 200 170 250 {}
N 120 200 170 200 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 120 280 120 500 {}
N 440 420 440 500 {}
N 280 420 280 500 {}
N 280 280 280 360 {}
N 190 530 190 540 {}
N 190 530 240 530 {}
N 160 530 190 530 {}
N 380 530 400 530 {}
N 380 530 380 540 {}
N 440 560 440 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 510 150 0 1 {name=n2s_p9 lab=VOUT1 sim_pinnumber=3}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 220 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 270 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 430 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 160 500 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 240 500 0 0 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 400 500 0 0 {name=Q2 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 190 540 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 280 570 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 440 570 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 380 540 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 230 110 0 1 {name=n2s_n10 lab=net8}
C {n2s_lab.sym} 120 200 0 0 {name=n2s_n11 lab=net2}
C {n2s_note_net.sym} 125 386 0 0 {name=n2s_t12 txt=net12}
C {n2s_note_net.sym} 285 316 0 0 {name=n2s_t13 txt=net10}
C {n2s_note_net.sym} 285 456 0 0 {name=n2s_t14 txt=net11}
C {n2s_note_net.sym} 445 456 0 0 {name=n2s_t15 txt=net9}
