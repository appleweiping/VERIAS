v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 420 100 420 {}
N 40 80 100 80 {}
N 540 370 620 370 {}
N 400 370 540 370 {}
N 400 230 400 370 {}
N 380 230 400 230 {}
N 540 230 540 370 {}
N 500 230 540 230 {}
N 40 370 60 370 {}
N 60 370 200 370 {}
N 200 230 200 370 {}
N 200 230 220 230 {}
N 60 230 60 370 {}
N 60 230 100 230 {}
N 460 260 460 340 {}
N 140 340 460 340 {}
N 140 260 140 340 {}
N 340 260 340 310 {}
N 260 310 340 310 {}
N 260 260 260 310 {}
N 340 130 620 130 {}
N 340 130 340 200 {}
N 40 140 140 140 {}
N 140 140 140 200 {}
N 460 180 460 200 {}
N 260 180 260 200 {}
N 440 230 440 250 {}
N 440 230 460 230 {}
N 320 230 320 250 {}
N 320 230 340 230 {}
N 280 230 280 250 {}
N 260 230 280 230 {}
N 160 230 160 250 {}
N 140 230 160 230 {}
C {n2s_vdd_pin.sym} 260 180 0 0 {name=n2s_p5 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 250 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 370 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 620 370 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 40 140 0 0 {name=n2s_p13 lab=IOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 620 130 0 1 {name=n2s_p14 lab=IOUT2 sim_pinnumber=6}
C {n2s_nmos4.sym} 100 200 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 220 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 200 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 500 200 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 250 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 320 250 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 440 250 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 460 180 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 100 80 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 100 420 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 40 80 0 0 {name=n2s_n9 lab=VDD}
C {n2s_lab.sym} 40 420 0 0 {name=n2s_n10 lab=VSS}
C {n2s_lab.sym} 300 310 0 0 {name=n2s_n15 lab=IB2}
C {n2s_lab.sym} 300 340 0 0 {name=n2s_n16 lab=IB1}
