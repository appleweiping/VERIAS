v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 350 760 360 {}
N 1080 210 1080 220 {}
N 1080 210 1110 210 {}
N 1110 210 1110 220 {}
N 1110 220 1160 220 {}
N 760 350 790 350 {}
N 790 350 790 480 {}
N 520 480 790 480 {}
N 520 390 520 480 {}
N 480 390 520 390 {}
N 760 210 1080 210 {}
N 760 210 760 350 {}
N 760 140 760 210 {}
N 50 220 90 220 {}
N 90 210 90 220 {}
N 90 210 120 210 {}
N 440 140 440 210 {}
N 120 210 440 210 {}
N 120 210 120 220 {}
N 530 390 720 390 {}
N 530 320 530 390 {}
N 440 320 530 320 {}
N 440 210 440 320 {}
N 440 320 440 360 {}
N 400 80 420 80 {}
N 420 70 420 80 {}
N 420 70 440 70 {}
N 440 70 440 80 {}
N 440 70 760 70 {}
N 760 70 760 80 {}
N 1080 280 1080 290 {}
N 1030 290 1080 290 {}
N 1030 290 1030 390 {}
N 1030 390 1040 390 {}
N 160 390 180 390 {}
N 180 290 180 390 {}
N 120 290 180 290 {}
N 120 280 120 290 {}
N 80 390 120 390 {}
N 760 420 760 430 {}
N 440 420 440 430 {}
N 1080 390 1090 390 {}
N 1080 350 1080 360 {}
N 1080 420 1080 430 {}
N 120 350 120 360 {}
N 120 420 120 430 {}
C {n2s_gnd_named_pin.sym} 440 430 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 50 220 0 0 {name=p4 lab=VOUT1 sim_pinnumber=2}
C {n2s_opin.sym} 1160 220 0 1 {name=p5 lab=VOUT2 sim_pinnumber=3}
C {n2s_ipin.sym} 400 80 0 0 {name=p3 lab=IB1 sim_pinnumber=4}
C {n2s_ipin.sym} 80 390 0 0 {name=p6 lab=VCONT1 sim_pinnumber=5}
C {n2s_ind_v.sym} 430 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 770 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 110 220 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_v.sym} 1090 220 0 1 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 360 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 360 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1040 360 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 760 430 0 0 {name=r2 lab=VSS}
C {n2s_lab.sym} 120 430 0 0 {name=n7 lab=VCONT1}
C {n2s_lab.sym} 120 350 0 0 {name=n8 lab=VCONT1}
C {n2s_lab.sym} 1080 430 0 0 {name=n9 lab=VCONT1}
C {n2s_lab.sym} 1080 350 0 0 {name=n10 lab=VCONT1}
C {n2s_lab.sym} 1090 390 0 0 {name=n11 lab=VCONT1}
C {n2s_note_net.sym} 136 277 0 0 {name=t12 txt=net13}
C {n2s_note_net.sym} 1041 295 0 0 {name=t13 txt=net19}
