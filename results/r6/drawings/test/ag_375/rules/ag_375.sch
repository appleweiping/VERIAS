v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 310 {}
N 120 310 120 320 {}
N 120 310 160 310 {}
N 160 310 160 350 {}
N 160 350 380 350 {}
N 350 110 380 110 {}
N 350 90 350 110 {}
N 340 90 350 90 {}
N 160 110 350 110 {}
N 420 140 420 150 {}
N 420 150 420 320 {}
N 420 150 440 150 {}
N 440 140 440 150 {}
N 440 140 460 140 {}
N 60 350 60 360 {}
N 60 350 80 350 {}
N 420 380 420 390 {}
N 120 380 120 390 {}
N 420 70 420 80 {}
N 120 70 120 80 {}
N 400 380 400 390 {}
N 100 380 100 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 390 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 460 140 0 1 {name=p9 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 340 90 0 0 {name=p8 lab=VB1 sim_pinnumber=4}
C {n2s_pmos3.sym} 160 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 380 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 80 320 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 380 320 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 420 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 60 360 0 0 {name=r4 lab=VSS}
C {n2s_lab_below.sym} 100 390 0 1 {name=n5 lab=0}
C {n2s_gnd_named.sym} 420 390 0 0 {name=r6 lab=VSS}
C {n2s_lab_below.sym} 400 390 0 1 {name=n7 lab=0}
