v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 120 340 {}
N 120 140 120 150 {}
N 160 110 180 110 {}
N 160 110 160 150 {}
N 120 150 160 150 {}
N 120 340 170 340 {}
N 170 340 170 390 {}
N 160 390 170 390 {}
N 120 340 120 360 {}
N 300 150 300 210 {}
N 300 210 300 220 {}
N 350 250 360 250 {}
N 300 210 350 210 {}
N 350 210 350 250 {}
N 340 250 350 250 {}
N 220 150 300 150 {}
N 220 140 220 150 {}
N 300 140 300 150 {}
N 340 110 350 110 {}
N 350 110 350 150 {}
N 350 150 400 150 {}
N 440 110 460 110 {}
N 440 110 440 180 {}
N 400 180 440 180 {}
N 400 150 400 180 {}
N 400 180 400 220 {}
N 350 110 360 110 {}
N 400 140 400 150 {}
N 300 280 300 360 {}
N 400 280 400 360 {}
N 500 140 500 150 {}
N 500 150 570 150 {}
N 370 390 370 400 {}
N 340 390 370 390 {}
N 400 420 400 430 {}
N 300 420 300 430 {}
N 120 420 120 430 {}
N 500 70 500 80 {}
N 400 70 400 80 {}
N 300 70 300 80 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 570 150 0 1 {name=n2s_p10 lab=IOUT1 sim_pinnumber=3}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 80 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 340 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 360 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 460 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 220 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 360 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pnp__t1.sym} 340 360 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 390 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 300 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 400 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 300 430 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 370 400 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 400 430 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 400 150 0 0 {name=n2s_n11 lab=net51}
C {n2s_lab.sym} 300 150 0 1 {name=n2s_n12 lab=net54}
C {n2s_lab_below.sym} 120 150 0 0 {name=n2s_n13 lab=net48}
C {n2s_note_net.sym} 405 316 0 0 {name=n2s_t14 txt=net56}
C {n2s_note_net.sym} 305 316 0 0 {name=n2s_t15 txt=net57}
