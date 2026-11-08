v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 290 300 290 {}
N 370 290 370 310 {}
N 340 290 370 290 {}
N 370 170 370 180 {}
N 340 180 370 180 {}
N 420 250 450 250 {}
N 340 320 340 340 {}
N 340 340 420 340 {}
N 420 250 420 340 {}
N 420 130 420 250 {}
N 340 130 420 130 {}
N 340 130 340 150 {}
N 50 250 340 250 {}
N 340 250 340 260 {}
N 340 210 340 250 {}
N 190 170 190 220 {}
N 160 170 190 170 {}
N 160 200 160 220 {}
N 250 180 300 180 {}
N 250 120 250 180 {}
N 160 120 250 120 {}
N 160 120 160 140 {}
N 160 110 160 120 {}
N 50 120 100 120 {}
N 100 170 120 170 {}
N 100 120 100 170 {}
N 100 80 100 120 {}
N 100 80 120 80 {}
N 190 30 190 80 {}
N 160 80 190 80 {}
N 160 30 160 50 {}
C {n2s_iopin.sym} 50 250 0 0 {name=n2s_p8 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 450 250 0 1 {name=n2s_p9 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 50 120 0 0 {name=n2s_p7 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 160 30 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 160 220 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=5}
C {n2s_pmos4.sym} 300 150 0 0 {name=M13 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 260 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 190 30 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 190 220 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 370 170 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 370 310 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 280 290 0 0 {name=n2s_n10 lab=C}
