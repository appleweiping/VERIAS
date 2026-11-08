v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 300 600 360 {}
N 600 360 600 400 {}
N 50 360 600 360 {}
N 50 310 50 360 {}
N 50 310 60 310 {}
N 600 230 760 230 {}
N 600 140 600 230 {}
N 600 230 600 240 {}
N 760 230 760 240 {}
N 760 230 800 230 {}
N 800 230 800 240 {}
N 800 240 840 240 {}
N 440 140 440 150 {}
N 480 110 560 110 {}
N 480 110 480 150 {}
N 440 150 480 150 {}
N 440 150 440 240 {}
N 330 110 400 110 {}
N 330 110 330 160 {}
N 280 160 330 160 {}
N 280 140 280 160 {}
N 280 160 280 240 {}
N 320 110 330 110 {}
N 180 290 190 290 {}
N 190 270 190 290 {}
N 190 270 240 270 {}
N 360 250 390 250 {}
N 390 250 390 270 {}
N 390 270 400 270 {}
N 20 270 60 270 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 600 460 600 470 {}
N 760 300 760 310 {}
N 440 300 440 310 {}
N 280 300 280 310 {}
C {n2s_ipin.sym} 20 270 0 0 {name=n2s_p10 lab=VREF sim_pinnumber=1}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_opin.sym} 840 240 0 1 {name=n2s_p9 lab=VOUT sim_pinnumber=3}
C {n2s_ipin.sym} 360 250 0 0 {name=n2s_p8 lab=VBIAS sim_pinnumber=4}
C {n2s_pmos3.sym} 320 80 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 60 240 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_nmos3.sym} 240 240 0 0 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 240 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 240 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 740 240 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 400 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 280 310 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 440 310 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 760 310 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 600 470 0 0 {name=n2s_r7 lab=0}
C {n2s_note.sym} -28 522 0 0 {name=n2s_t11 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 160 0 0 {name=n2s_n12 lab=net2}
C {n2s_lab.sym} 600 360 0 0 {name=n2s_n13 lab=net1}
C {n2s_lab.sym} 440 150 0 0 {name=n2s_n14 lab=net4}
C {n2s_note_net.sym} 204 275 0 0 {name=n2s_t15 txt=net3}
