v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 200 560 210 {}
N 350 200 560 200 {}
N 350 110 350 200 {}
N 350 110 380 110 {}
N 560 210 560 250 {}
N 560 250 570 250 {}
N 600 300 600 360 {}
N 600 300 660 300 {}
N 660 220 660 300 {}
N 600 220 660 220 {}
N 600 210 600 220 {}
N 600 140 600 210 {}
N 560 210 600 210 {}
N 220 110 240 110 {}
N 160 110 220 110 {}
N 530 110 560 110 {}
N 220 10 220 110 {}
N 220 10 530 10 {}
N 530 10 530 110 {}
N 500 130 530 130 {}
N 530 110 530 130 {}
N 480 250 480 280 {}
N 470 250 480 250 {}
N 480 280 640 280 {}
N 640 250 640 280 {}
N 630 250 640 250 {}
N 440 280 480 280 {}
N 440 280 440 360 {}
N 320 250 410 250 {}
N 370 150 380 150 {}
N 370 150 370 160 {}
N 320 160 370 160 {}
N 280 140 280 160 {}
N 280 160 320 160 {}
N 320 160 320 250 {}
N 320 250 320 290 {}
N 280 290 320 290 {}
N 280 280 280 290 {}
N 120 140 120 360 {}
N 280 310 280 360 {}
N 250 310 280 310 {}
N 250 210 250 310 {}
N 250 210 280 210 {}
N 280 210 280 220 {}
N 540 390 540 400 {}
N 540 390 560 390 {}
N 220 390 220 400 {}
N 220 390 240 390 {}
N 600 420 600 430 {}
N 440 420 440 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p4 lab=vss! sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_pmos3.sym} 160 80 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 380 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_pmos3.sym} 560 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 270 220 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 470 240 0 1 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 570 240 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 360 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 240 360 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 360 0 0 {name=R5 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 560 360 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 280 430 0 0 {name=n2s_r5 lab=vss!}
C {n2s_gnd_named.sym} 220 400 0 0 {name=n2s_r6 lab=vss!}
C {n2s_gnd_named.sym} 440 430 0 0 {name=n2s_r7 lab=vss!}
C {n2s_gnd_named.sym} 600 430 0 0 {name=n2s_r8 lab=vss!}
C {n2s_gnd_named.sym} 540 400 0 0 {name=n2s_r9 lab=vss!}
C {n2s_note.sym} 92 502 0 0 {name=n2s_t10 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 320 160 0 0 {name=n2s_n11 lab=net2}
C {n2s_lab.sym} 560 210 0 0 {name=n2s_n12 lab=net3}
C {n2s_lab.sym} 220 110 0 0 {name=n2s_n13 lab=net7}
C {n2s_lab.sym} 480 280 0 0 {name=n2s_n14 lab=net1}
C {n2s_note_net.sym} 125 246 0 0 {name=n2s_t15 txt=net6}
C {n2s_note_net.sym} 254 197 0 0 {name=n2s_t16 txt=net4}
