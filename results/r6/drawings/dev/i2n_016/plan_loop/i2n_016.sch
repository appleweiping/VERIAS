v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 960 110 1280 110 {}
N 960 10 960 110 {}
N 870 10 960 10 {}
N 870 10 870 110 {}
N 870 110 880 110 {}
N 860 110 870 110 {}
N 860 110 860 300 {}
N 610 300 860 300 {}
N 160 110 610 110 {}
N 610 110 610 300 {}
N 580 300 610 300 {}
N 120 140 120 280 {}
N 120 280 460 280 {}
N 120 280 120 450 {}
N 120 450 290 450 {}
N 120 450 120 590 {}
N 680 410 680 450 {}
N 680 450 690 450 {}
N 680 410 920 410 {}
N 920 140 920 410 {}
N 680 400 680 410 {}
N 450 400 680 400 {}
N 450 320 450 400 {}
N 450 320 460 320 {}
N 920 410 920 420 {}
N 520 450 520 480 {}
N 350 450 520 450 {}
N 520 480 760 480 {}
N 760 450 760 480 {}
N 750 450 760 450 {}
N 520 480 520 590 {}
N 1320 140 1320 250 {}
N 920 480 920 590 {}
N 990 620 990 630 {}
N 960 620 990 620 {}
N 60 620 80 620 {}
N 60 620 60 630 {}
N 920 650 920 660 {}
N 520 650 520 660 {}
N 120 650 120 660 {}
N 1320 310 1320 320 {}
N 1320 70 1320 80 {}
N 920 70 920 80 {}
N 120 70 120 80 {}
C {n2s_gnd_named_pin.sym} 1320 320 0 0 {name=n2s_p4 lab=vss! sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_pmos3.sym} 160 80 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1280 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 460 250 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v_fv.sym} 1310 250 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 290 440 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 750 440 0 1 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 910 420 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 80 590 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 510 590 0 0 {name=R5 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 960 590 0 1 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 1320 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 120 660 0 0 {name=n2s_r5 lab=vss!}
C {n2s_gnd_named.sym} 60 630 0 0 {name=n2s_r6 lab=vss!}
C {n2s_gnd_named.sym} 520 660 0 0 {name=n2s_r7 lab=vss!}
C {n2s_gnd_named.sym} 920 660 0 0 {name=n2s_r8 lab=vss!}
C {n2s_gnd_named.sym} 990 630 0 0 {name=n2s_r9 lab=vss!}
C {n2s_note.sym} 42 732 0 0 {name=n2s_t10 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 680 410 0 0 {name=n2s_n11 lab=net2}
C {n2s_lab.sym} 120 280 0 0 {name=n2s_n12 lab=net3}
C {n2s_lab.sym} 610 300 0 0 {name=n2s_n13 lab=net7}
C {n2s_lab.sym} 520 480 0 0 {name=n2s_n14 lab=net1}
C {n2s_note_net.sym} 925 531 0 0 {name=n2s_t15 txt=net4}
C {n2s_note_net.sym} 1325 191 0 0 {name=n2s_t16 txt=net6}
