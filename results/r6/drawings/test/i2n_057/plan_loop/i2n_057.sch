v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 110 570 110 {}
N 560 80 560 110 {}
N 560 80 690 80 {}
N 690 80 1080 80 {}
N 1080 80 1080 210 {}
N 1080 210 1080 220 {}
N 1080 210 1110 210 {}
N 1110 210 1110 220 {}
N 1110 220 1160 220 {}
N 690 80 690 420 {}
N 660 420 690 420 {}
N 660 400 680 400 {}
N 680 400 680 410 {}
N 680 410 700 410 {}
N 1080 490 1080 500 {}
N 1110 500 1160 500 {}
N 1110 490 1110 500 {}
N 1080 490 1110 490 {}
N 700 410 1080 410 {}
N 1080 410 1080 490 {}
N 700 410 700 670 {}
N 630 670 700 670 {}
N 150 250 640 250 {}
N 640 110 640 250 {}
N 630 110 640 110 {}
N 640 250 640 340 {}
N 530 340 640 340 {}
N 530 340 530 390 {}
N 530 390 540 390 {}
N 530 430 530 530 {}
N 530 430 540 430 {}
N 530 530 530 670 {}
N 530 670 570 670 {}
N 150 530 530 530 {}
N 50 530 90 530 {}
N 50 250 90 250 {}
N 1080 560 1080 570 {}
N 1080 280 1080 290 {}
C {n2s_opin.sym} 1160 500 0 1 {name=n2s_p5 lab=Vout_n sim_pinnumber=1}
C {n2s_opin.sym} 1160 220 0 1 {name=n2s_p6 lab=Vout_p sim_pinnumber=2}
C {n2s_ipin.sym} 50 530 0 0 {name=n2s_p4 lab=Vin_p sim_pinnumber=3}
C {n2s_ipin.sym} 50 250 0 0 {name=n2s_p3 lab=Vin_n sim_pinnumber=4}
C {n2s_cap_h.sym} 630 100 0 1 {name=C3 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 240 0 1 {name=C6 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1070 220 0 0 {name=C2 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_FD.sym} 540 360 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_cap_h.sym} 150 520 0 1 {name=C5 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 1090 500 0 1 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 570 660 0 0 {name=C4 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 1080 290 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 1080 570 0 0 {name=n2s_r2 lab=0}
C {n2s_note.sym} -8 712 0 0 {name=n2s_t7 txt="OPAMP_FD (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 640 250 0 0 {name=n2s_n8 lab=net1}
C {n2s_lab.sym} 530 530 0 0 {name=n2s_n9 lab=net2}
