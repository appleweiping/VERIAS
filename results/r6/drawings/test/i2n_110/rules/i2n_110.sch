v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 170 110 {}
N 120 140 120 150 {}
N 160 390 170 390 {}
N 170 340 170 390 {}
N 120 340 170 340 {}
N 90 150 120 150 {}
N 90 110 90 150 {}
N 90 110 120 110 {}
N 120 150 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 340 {}
N 170 110 220 110 {}
N 120 340 120 360 {}
N 240 250 250 250 {}
N 240 250 240 280 {}
N 240 280 280 280 {}
N 280 280 280 360 {}
N 210 250 240 250 {}
N 210 150 210 250 {}
N 210 150 220 150 {}
N 480 250 490 250 {}
N 490 160 490 250 {}
N 440 160 490 160 {}
N 400 160 440 160 {}
N 440 140 440 160 {}
N 310 250 410 250 {}
N 410 250 410 290 {}
N 410 290 440 290 {}
N 440 280 440 290 {}
N 410 210 410 250 {}
N 410 210 440 210 {}
N 440 210 440 220 {}
N 340 130 350 130 {}
N 350 110 350 130 {}
N 350 110 400 110 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 400 160 0 0 {name=n2s_p5 lab=vref sim_pinnumber=2}
C {n2s_nmos4.sym} 160 80 0 1 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 220 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_pmos3.sym} 400 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 310 240 0 1 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 480 220 0 1 {name=Q1 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 360 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 120 430 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 280 430 0 0 {name=n2s_r4 lab=0}
C {n2s_note.sym} 92 482 0 0 {name=n2s_t6 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 150 0 0 {name=n2s_n7 lab=net1}
C {n2s_lab.sym} 410 250 0 0 {name=n2s_n8 lab=net4}
C {n2s_lab.sym} 240 250 0 0 {name=n2s_n9 lab=net5}
C {n2s_note_net.sym} 364 115 0 0 {name=n2s_t10 txt=net3}
