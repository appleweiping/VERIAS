v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 350 600 350 {}
N 560 350 560 460 {}
N 360 460 560 460 {}
N 360 410 360 460 {}
N 340 410 360 410 {}
N 390 110 400 110 {}
N 600 150 600 350 {}
N 600 140 600 150 {}
N 600 350 600 360 {}
N 320 110 390 110 {}
N 390 10 390 110 {}
N 390 10 560 10 {}
N 560 150 600 150 {}
N 560 10 560 150 {}
N 830 110 880 110 {}
N 830 10 830 110 {}
N 560 10 830 10 {}
N 760 150 760 350 {}
N 760 350 760 360 {}
N 720 350 760 350 {}
N 720 350 720 390 {}
N 640 390 720 390 {}
N 760 140 760 150 {}
N 760 150 810 150 {}
N 810 110 810 150 {}
N 800 110 810 110 {}
N 440 210 440 220 {}
N 440 210 480 210 {}
N 480 210 480 350 {}
N 440 350 480 350 {}
N 210 390 220 390 {}
N 210 340 210 390 {}
N 210 340 440 340 {}
N 440 340 440 350 {}
N 440 350 440 360 {}
N 920 140 920 190 {}
N 800 390 840 390 {}
N 840 190 840 390 {}
N 840 190 920 190 {}
N 920 280 920 290 {}
N 920 290 960 290 {}
N 960 190 960 290 {}
N 920 190 960 190 {}
N 150 250 190 250 {}
N 190 250 190 280 {}
N 190 280 320 280 {}
N 320 250 320 280 {}
N 310 250 320 250 {}
N 190 280 190 430 {}
N 190 430 220 430 {}
N 440 140 440 150 {}
N 410 150 440 150 {}
N 410 150 410 290 {}
N 410 290 440 290 {}
N 440 280 440 290 {}
N 280 140 280 150 {}
N 240 150 280 150 {}
N 240 150 240 250 {}
N 240 250 250 250 {}
N 80 250 90 250 {}
N 80 250 80 280 {}
N 80 280 120 280 {}
N 120 280 120 360 {}
N 920 210 920 220 {}
N 890 210 920 210 {}
N 890 210 890 310 {}
N 890 310 920 310 {}
N 920 310 920 360 {}
N 860 390 860 400 {}
N 860 390 880 390 {}
N 380 390 400 390 {}
N 380 390 380 400 {}
N 60 390 80 390 {}
N 60 390 60 400 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 920 420 920 430 {}
N 760 420 760 430 {}
N 600 420 600 430 {}
N 440 420 440 430 {}
N 120 420 120 430 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_pmos3.sym} 320 80 0 1 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 80 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 800 80 0 1 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 150 240 0 1 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 250 240 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 430 220 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 910 220 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 80 360 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 220 360 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_pnp.sym} 400 360 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 640 360 0 1 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 360 0 1 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 880 360 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_gnd.sym} 120 430 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 60 400 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 440 430 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 380 400 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 600 430 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 760 430 0 0 {name=n2s_r11 lab=0}
C {n2s_gnd.sym} 920 430 0 0 {name=n2s_r12 lab=0}
C {n2s_gnd.sym} 860 400 0 0 {name=n2s_r13 lab=0}
C {n2s_note.sym} 52 492 0 0 {name=n2s_t14 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 390 110 0 0 {name=n2s_n15 lab=net8}
C {n2s_lab.sym} 760 150 0 0 {name=n2s_n16 lab=net1}
C {n2s_lab.sym} 920 190 0 0 {name=n2s_n17 lab=net2}
C {n2s_lab.sym} 440 350 0 0 {name=n2s_n18 lab=net4}
C {n2s_lab.sym} 190 280 0 0 {name=n2s_n19 lab=net6}
C {n2s_note_net.sym} 414 295 0 0 {name=n2s_t20 txt=net9}
C {n2s_note_net.sym} 894 315 0 0 {name=n2s_t21 txt=net3}
C {n2s_note_net.sym} 249 137 0 0 {name=n2s_t22 txt=net7}
C {n2s_note_net.sym} 89 267 0 0 {name=n2s_t23 txt=net5}
