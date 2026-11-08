v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 140 60 140 {}
N 60 140 60 150 {}
N 60 150 120 150 {}
N 120 140 120 150 {}
N 120 150 120 200 {}
N 120 200 760 200 {}
N 760 140 760 200 {}
N 240 180 280 180 {}
N 280 170 280 180 {}
N 280 140 280 170 {}
N 600 140 600 170 {}
N 280 170 600 170 {}
N 820 80 840 80 {}
N 820 70 820 80 {}
N 760 70 820 70 {}
N 760 60 760 70 {}
N 600 60 760 60 {}
N 600 60 600 80 {}
N 760 70 760 80 {}
N 40 80 60 80 {}
N 60 70 60 80 {}
N 60 70 120 70 {}
N 120 70 120 80 {}
N 280 60 280 80 {}
N 120 60 280 60 {}
N 120 60 120 70 {}
N 340 110 340 120 {}
N 280 110 340 110 {}
N 180 110 180 120 {}
N 120 110 180 110 {}
N 720 110 760 110 {}
N 720 110 720 120 {}
N 560 110 600 110 {}
N 560 110 560 120 {}
N 800 110 840 110 {}
N 40 110 80 110 {}
N 230 110 240 110 {}
N 640 110 650 110 {}
C {n2s_gnd_named_pin.sym} 180 120 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 40 80 0 0 {name=p7 lab=VOUT1 sim_pinnumber=2}
C {n2s_opin.sym} 840 80 0 1 {name=p8 lab=VOUT2 sim_pinnumber=3}
C {n2s_ipin.sym} 40 110 0 0 {name=p9 lab=VLO1 sim_pinnumber=4}
C {n2s_ipin.sym} 840 110 0 1 {name=p11 lab=VLO2 sim_pinnumber=5}
C {n2s_iopin.sym} 240 180 0 0 {name=p5 lab=VBB1 sim_pinnumber=6}
C {n2s_iopin.sym} 40 140 0 0 {name=p6 lab=VBB2 sim_pinnumber=7}
C {n2s_nmos4.sym} 80 80 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 80 0 0 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 640 80 0 1 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 800 80 0 1 {name=M9 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 340 120 0 0 {name=r2 lab=VSS}
C {n2s_gnd_named.sym} 560 120 0 0 {name=r3 lab=VSS}
C {n2s_gnd_named.sym} 720 120 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 650 110 0 0 {name=n10 lab=VLO1}
C {n2s_lab.sym} 230 110 0 0 {name=n12 lab=VLO2}
