v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 210 150 {}
N 210 10 210 150 {}
N 210 10 550 10 {}
N 550 10 640 10 {}
N 640 110 720 110 {}
N 640 10 640 110 {}
N 640 10 800 10 {}
N 800 10 800 110 {}
N 800 110 1010 110 {}
N 1010 110 1040 110 {}
N 120 140 120 150 {}
N 550 10 550 110 {}
N 550 110 560 110 {}
N 1010 110 1010 410 {}
N 980 410 1010 410 {}
N 120 150 120 220 {}
N 850 430 860 430 {}
N 850 430 850 480 {}
N 850 480 1030 480 {}
N 1030 390 1030 480 {}
N 1030 390 1040 390 {}
N 1040 390 1050 390 {}
N 1110 250 1120 250 {}
N 1120 250 1120 350 {}
N 1040 350 1120 350 {}
N 1040 350 1040 390 {}
N 600 210 600 220 {}
N 600 140 600 210 {}
N 320 250 570 250 {}
N 570 210 570 250 {}
N 570 210 600 210 {}
N 760 280 760 390 {}
N 760 390 860 390 {}
N 760 390 760 500 {}
N 230 110 240 110 {}
N 230 110 230 160 {}
N 160 250 230 250 {}
N 230 160 230 250 {}
N 280 140 280 160 {}
N 230 160 280 160 {}
N 280 160 280 220 {}
N 600 280 600 500 {}
N 1080 140 1080 150 {}
N 1040 150 1080 150 {}
N 1040 150 1040 250 {}
N 1040 250 1050 250 {}
N 1110 390 1120 390 {}
N 1120 390 1120 420 {}
N 1080 420 1120 420 {}
N 1080 420 1080 500 {}
N 760 140 760 220 {}
N 1020 530 1020 540 {}
N 1020 530 1040 530 {}
N 700 530 720 530 {}
N 700 530 700 540 {}
N 540 530 560 530 {}
N 540 530 540 540 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 1080 560 1080 570 {}
N 760 560 760 570 {}
N 600 560 600 570 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_cap_v.sym} 110 80 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 220 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 750 220 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1050 240 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 860 360 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_h.sym} 1050 380 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 560 500 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 720 500 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 1040 500 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_gnd.sym} 120 290 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 280 290 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 600 570 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 540 540 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 760 570 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 700 540 0 0 {name=n2s_r11 lab=0}
C {n2s_gnd.sym} 1080 570 0 0 {name=n2s_r12 lab=0}
C {n2s_gnd.sym} 1020 540 0 0 {name=n2s_r13 lab=0}
C {n2s_note.sym} 92 622 0 0 {name=n2s_t14 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 150 0 0 {name=n2s_n15 lab=net8}
C {n2s_lab.sym} 230 160 0 0 {name=n2s_n16 lab=net1}
C {n2s_lab.sym} 600 210 0 0 {name=n2s_n17 lab=net2}
C {n2s_lab.sym} 760 390 0 0 {name=n2s_n18 lab=net4}
C {n2s_lab.sym} 1040 390 0 0 {name=n2s_n19 lab=net6}
C {n2s_note_net.sym} 605 386 0 0 {name=n2s_t20 txt=net3}
C {n2s_note_net.sym} 1049 155 0 0 {name=n2s_t21 txt=net7}
C {n2s_note_net.sym} 1089 407 0 0 {name=n2s_t22 txt=net5}
C {n2s_note_net.sym} 765 176 0 0 {name=n2s_t23 txt=net9}
