v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 250 120 250 {}
N 100 170 120 170 {}
N 20 210 40 210 {}
N 40 250 60 250 {}
N 40 210 40 250 {}
N 40 170 40 210 {}
N 40 170 60 170 {}
N 150 230 200 230 {}
N 150 210 150 230 {}
N 100 210 150 210 {}
N 100 210 100 220 {}
N 100 200 100 210 {}
N 330 230 360 230 {}
N 240 230 270 230 {}
N 400 230 460 230 {}
N 360 260 360 280 {}
N 360 280 460 280 {}
N 240 280 360 280 {}
N 240 260 240 280 {}
N 240 180 240 200 {}
N 360 180 360 200 {}
N 240 180 360 180 {}
N 180 180 240 180 {}
C {n2s_iopin.sym} 180 180 0 0 {name=n2s_p1 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 460 280 0 1 {name=n2s_p2 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 460 230 0 1 {name=n2s_p3 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 270 230 0 0 {name=n2s_p4 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 330 230 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=5}
C {n2s_pmos4_fv.sym} 200 200 0 0 {name=M13 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 200 0 1 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 100 140 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 120 170 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 100 280 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 120 250 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 20 210 0 0 {name=n2s_n10 lab=C}
