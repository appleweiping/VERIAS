v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 80 530 80 {}
N 520 40 520 80 {}
N 370 40 520 40 {}
N 80 40 370 40 {}
N 80 40 80 110 {}
N 80 110 90 110 {}
N 530 80 740 80 {}
N 740 80 740 170 {}
N 600 170 740 170 {}
N 600 170 600 220 {}
N 530 80 530 100 {}
N 510 100 530 100 {}
N 510 100 510 120 {}
N 500 120 510 120 {}
N 370 30 370 40 {}
N 500 140 510 140 {}
N 510 140 510 150 {}
N 510 150 550 150 {}
N 550 150 550 280 {}
N 330 280 550 280 {}
N 330 240 330 280 {}
N 300 240 330 240 {}
N 300 210 300 240 {}
N 280 210 300 210 {}
N 280 210 280 220 {}
N 640 110 670 110 {}
N 630 110 640 110 {}
N 550 150 640 150 {}
N 640 110 640 150 {}
N 530 110 570 110 {}
N 530 110 530 200 {}
N 480 200 530 200 {}
N 470 250 480 250 {}
N 480 200 480 250 {}
N 350 110 380 110 {}
N 350 110 350 200 {}
N 350 200 480 200 {}
N 240 110 250 110 {}
N 240 110 240 150 {}
N 240 150 380 150 {}
N 150 110 240 110 {}
N 320 70 350 70 {}
N 320 70 320 110 {}
N 310 110 320 110 {}
N 370 230 400 230 {}
N 400 230 400 250 {}
N 400 250 410 250 {}
N 600 280 600 290 {}
N 280 280 280 290 {}
C {n2s_iopin.sym} 540 140 0 1 {name=n2s_p5 lab=Vout_n sim_pinnumber=1}
C {n2s_iopin.sym} 670 110 0 1 {name=n2s_p6 lab=Vout_p sim_pinnumber=2}
C {n2s_iopin.sym} 350 70 0 1 {name=n2s_p4 lab=Vin_p sim_pinnumber=3}
C {n2s_iopin.sym} 370 230 0 0 {name=n2s_p3 lab=Vin_n sim_pinnumber=4}
C {n2s_cap_h.sym} 150 100 0 1 {name=C4 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 250 100 0 0 {name=C5 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_FD.sym} 380 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_cap_h.sym} 570 100 0 0 {name=C3 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 270 220 0 0 {name=C2 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 470 240 0 1 {name=C6 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 590 220 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 280 290 0 0 {name=n2s_r1 lab=0}
C {n2s_gnd.sym} 600 290 0 0 {name=n2s_r2 lab=0}
C {n2s_lab.sym} 370 30 0 0 {name=n2s_n7 lab=Vout_n}
C {n2s_note.sym} 82 342 0 0 {name=n2s_t8 txt="OPAMP_FD (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 480 200 0 0 {name=n2s_n9 lab=net1}
C {n2s_lab.sym} 240 110 0 0 {name=n2s_n10 lab=net2}
