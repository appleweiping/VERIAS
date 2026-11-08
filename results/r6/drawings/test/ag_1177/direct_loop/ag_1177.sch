v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 240 660 240 {}
N 20 240 240 240 {}
N 640 180 660 180 {}
N 620 180 640 180 {}
N 620 210 640 210 {}
N 640 180 640 210 {}
N 640 150 640 180 {}
N 620 150 640 150 {}
N 520 180 580 180 {}
N 440 180 460 180 {}
N 20 180 40 180 {}
N 40 180 60 180 {}
N 40 210 60 210 {}
N 40 180 40 210 {}
N 40 150 40 180 {}
N 40 150 60 150 {}
N 100 180 160 180 {}
N 220 180 240 180 {}
N 340 350 440 350 {}
N 240 350 340 350 {}
N 160 350 240 350 {}
N 440 320 440 350 {}
N 240 320 240 350 {}
N 440 320 460 320 {}
N 460 290 460 320 {}
N 440 290 460 290 {}
N 220 320 240 320 {}
N 220 290 220 320 {}
N 220 290 240 290 {}
N 240 200 370 200 {}
N 370 200 370 290 {}
N 370 290 400 290 {}
N 310 230 440 230 {}
N 310 230 310 290 {}
N 280 290 310 290 {}
N 440 240 440 260 {}
N 440 230 440 240 {}
N 440 180 440 230 {}
N 440 160 440 180 {}
N 240 240 240 260 {}
N 240 200 240 240 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 440 80 440 100 {}
N 340 80 440 80 {}
N 240 80 340 80 {}
N 240 80 240 100 {}
N 340 50 340 80 {}
C {n2s_gnd_named_pin.sym} 340 350 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 20 240 0 0 {name=n2s_p5 lab=VOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 660 240 0 1 {name=n2s_p6 lab=VOUT2 sim_pinnumber=3}
C {n2s_iopin.sym} 340 50 0 0 {name=n2s_p1 lab=IB1 sim_pinnumber=4}
C {n2s_iopin.sym} 20 180 0 0 {name=n2s_p4 lab=VCONT1 sim_pinnumber=5}
C {n2s_ind_v.sym} 230 100 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 430 100 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 280 260 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 260 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 220 170 0 1 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 460 170 0 0 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 100 150 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 580 150 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 160 350 0 0 {name=n2s_n3 lab=VSS}
C {n2s_lab.sym} 660 180 0 0 {name=n2s_n7 lab=VCONT1}
