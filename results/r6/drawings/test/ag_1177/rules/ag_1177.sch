v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 250 520 340 {}
N 480 250 520 250 {}
N 400 340 520 340 {}
N 400 250 400 340 {}
N 310 250 400 250 {}
N 520 340 630 340 {}
N 630 210 630 340 {}
N 600 210 600 220 {}
N 600 210 630 210 {}
N 640 110 670 110 {}
N 630 110 640 110 {}
N 630 210 640 210 {}
N 640 110 640 210 {}
N 400 110 410 110 {}
N 340 110 400 110 {}
N 340 90 340 110 {}
N 340 90 350 90 {}
N 530 250 560 250 {}
N 530 190 530 250 {}
N 440 190 530 190 {}
N 440 190 440 220 {}
N 400 110 400 190 {}
N 400 190 440 190 {}
N 310 110 340 110 {}
N 120 150 120 210 {}
N 120 140 120 150 {}
N 80 110 90 110 {}
N 90 150 120 150 {}
N 90 110 90 150 {}
N 110 210 120 210 {}
N 110 210 110 250 {}
N 110 250 120 250 {}
N 120 280 120 290 {}
N 90 290 120 290 {}
N 90 250 90 290 {}
N 90 250 110 250 {}
N 120 210 120 220 {}
N 100 110 120 110 {}
N 90 110 100 110 {}
N 120 70 120 80 {}
N 100 70 120 70 {}
N 100 70 100 110 {}
N 540 110 570 110 {}
N 530 90 540 90 {}
N 540 90 540 110 {}
N 470 110 540 110 {}
N 160 250 250 250 {}
N 160 110 250 110 {}
N 600 280 600 290 {}
N 440 280 440 290 {}
C {n2s_gnd_named_pin.sym} 440 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 350 90 0 1 {name=p5 lab=VOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 670 110 0 1 {name=p6 lab=VOUT2 sim_pinnumber=3}
C {n2s_iopin.sym} 530 90 0 0 {name=p3 lab=IB1 sim_pinnumber=4}
C {n2s_iopin.sym} 80 110 0 0 {name=p4 lab=VCONT1 sim_pinnumber=5}
C {n2s_pmos4.sym} 160 80 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 310 100 0 1 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 470 100 0 1 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 570 100 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 160 220 0 1 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 310 240 0 1 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 220 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 600 290 0 0 {name=r2 lab=VSS}
C {n2s_note_net.sym} 191 97 0 0 {name=t7 txt=net13}
C {n2s_note_net.sym} 191 237 0 0 {name=t8 txt=net19}
