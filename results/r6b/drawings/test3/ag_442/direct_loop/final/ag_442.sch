v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 450 420 450 {}
N 370 410 370 450 {}
N 370 410 380 410 {}
N 420 440 420 450 {}
N 230 450 280 450 {}
N 230 410 230 450 {}
N 230 410 240 410 {}
N 280 440 280 450 {}
N 20 450 50 450 {}
N 50 450 100 450 {}
N 50 410 50 450 {}
N 50 410 60 410 {}
N 100 440 100 450 {}
N 420 340 420 380 {}
N 420 200 480 200 {}
N 420 200 420 280 {}
N 420 160 420 200 {}
N 280 340 280 380 {}
N 280 260 280 280 {}
N 100 260 100 380 {}
N 330 230 330 240 {}
N 280 230 330 230 {}
N 50 230 50 240 {}
N 50 230 100 230 {}
N 160 230 240 230 {}
N 140 230 160 230 {}
N 160 180 160 230 {}
N 100 180 160 180 {}
N 100 180 100 200 {}
N 100 160 100 180 {}
N 360 130 380 130 {}
N 360 130 360 180 {}
N 280 180 360 180 {}
N 220 130 220 180 {}
N 220 180 280 180 {}
N 280 180 280 200 {}
N 280 160 280 180 {}
N 220 130 240 130 {}
N 140 130 220 130 {}
N 60 100 100 100 {}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 50 240 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 480 200 0 1 {name=n2s_p11 lab=VOUT1 sim_pinnumber=3}
C {n2s_pmos_bs3__t1.sym} 140 100 0 1 {name=M5 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 240 100 0 0 {name=M4 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 380 100 0 0 {name=M7 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos4__t1.sym} 140 200 0 1 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos4__t1.sym} 240 200 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_v__t1.sym} 270 280 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 410 280 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 60 380 0 0 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 240 380 0 0 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 380 380 0 0 {name=Q2 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 280 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 330 240 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 100 450 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 280 450 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 420 450 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 60 100 0 0 {name=n2s_n9 lab=VDD}
C {n2s_lab.sym} 20 450 0 0 {name=n2s_n10 lab=VSS}
