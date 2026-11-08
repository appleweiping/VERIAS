v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 10 240 140 240 {}
N 560 160 560 240 {}
N 140 240 560 240 {}
N 140 160 140 240 {}
N 350 30 350 200 {}
N 500 160 500 200 {}
N 350 200 500 200 {}
N 200 200 350 200 {}
N 200 160 200 200 {}
N 530 40 530 70 {}
N 560 70 560 100 {}
N 530 70 560 70 {}
N 500 70 530 70 {}
N 500 70 500 100 {}
N 170 40 170 70 {}
N 200 70 200 100 {}
N 170 70 200 70 {}
N 140 70 170 70 {}
N 140 70 140 100 {}
N 10 310 30 310 {}
N 530 130 530 140 {}
N 530 130 560 130 {}
N 500 130 530 130 {}
N 170 130 170 140 {}
N 170 130 200 130 {}
N 140 130 170 130 {}
N 410 130 460 130 {}
N 240 130 290 130 {}
N 600 130 640 130 {}
N 10 130 100 130 {}
C {n2s_gnd_named_pin.sym} 170 140 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 170 40 0 0 {name=n2s_p9 lab=VOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 530 40 0 0 {name=n2s_p10 lab=VOUT2 sim_pinnumber=3}
C {n2s_iopin.sym} 10 130 0 0 {name=n2s_p5 lab=VLO1 sim_pinnumber=4}
C {n2s_iopin.sym} 640 130 0 1 {name=n2s_p6 lab=VLO2 sim_pinnumber=5}
C {n2s_iopin.sym} 350 30 0 0 {name=n2s_p8 lab=VBB1 sim_pinnumber=6}
C {n2s_iopin.sym} 10 240 0 0 {name=n2s_p7 lab=VBB2 sim_pinnumber=7}
C {n2s_nmos4.sym} 100 100 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 100 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 460 100 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 600 100 0 1 {name=M9 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 530 140 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 30 310 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 10 310 0 0 {name=n2s_n4 lab=VSS}
C {n2s_lab.sym} 290 130 0 0 {name=n2s_n11 lab=VLO2}
C {n2s_lab.sym} 410 130 0 0 {name=n2s_n12 lab=VLO1}
