v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 480 180 520 180 {}
N 480 160 480 180 {}
N 380 260 380 300 {}
N 380 170 380 200 {}
N 380 160 380 170 {}
N 420 130 440 130 {}
N 420 130 420 170 {}
N 380 170 420 170 {}
N 320 170 380 170 {}
N 320 130 320 170 {}
N 300 230 340 230 {}
N 280 230 300 230 {}
N 320 130 340 130 {}
N 280 130 320 130 {}
N 290 330 290 360 {}
N 280 330 290 330 {}
N 240 260 240 300 {}
N 300 180 300 230 {}
N 240 180 300 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 180 180 240 180 {}
N 180 160 180 180 {}
N 110 130 140 130 {}
N 110 130 110 180 {}
N 40 180 110 180 {}
N 110 180 110 330 {}
N 80 330 110 330 {}
N 40 180 40 300 {}
N 40 160 40 180 {}
N 10 360 40 360 {}
N 10 100 40 100 {}
C {n2s_vdd_pin.sym} 40 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 40 360 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 520 180 0 1 {name=n2s_p12 lab=IOUT1 sim_pinnumber=3}
C {n2s_res_v__t1.sym} 30 100 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos_bs3__t1.sym} 80 300 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 140 100 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 100 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 200 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pnp__t1.sym} 280 300 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pmos3__t1.sym} 340 100 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 200 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 370 300 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 440 100 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 180 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 240 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 380 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 480 100 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 240 360 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 290 360 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 380 360 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 10 100 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 10 360 0 0 {name=n2s_n11 lab=VSS}
