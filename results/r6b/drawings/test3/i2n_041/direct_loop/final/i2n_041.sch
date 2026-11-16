v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 250 440 280 {}
N 420 250 440 250 {}
N 140 160 160 160 {}
N 140 160 140 280 {}
N 140 280 220 280 {}
N 220 260 220 280 {}
N 220 200 380 200 {}
N 380 200 380 220 {}
N 380 120 380 200 {}
N 40 250 40 280 {}
N 40 250 60 250 {}
N 100 200 100 220 {}
N 100 120 160 120 {}
N 100 120 100 140 {}
N 350 40 350 140 {}
N 280 140 350 140 {}
N 380 40 380 60 {}
N 480 40 520 40 {}
N 480 40 480 220 {}
N 380 40 480 40 {}
N 350 40 380 40 {}
N 100 40 350 40 {}
N 100 40 100 60 {}
C {n2s_iopin.sym} 520 40 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=1}
C {n2s_res_v__t1.sym} 90 60 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 90 140 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 60 220 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_bb_OPAMP_SE.sym} 160 90 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_vsrc__t1.sym} 200 200 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_res_v__t1.sym} 370 60 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 420 220 0 1 {name=Q2 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_res_v__t1.sym} 470 220 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_gnd.sym} 100 280 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 40 280 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 380 280 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 440 280 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 480 280 0 0 {name=n2s_r5 lab=0}
