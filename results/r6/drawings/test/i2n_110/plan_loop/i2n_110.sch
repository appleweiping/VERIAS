v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 420 760 430 {}
N 370 430 760 430 {}
N 370 290 370 430 {}
N 370 290 380 290 {}
N 760 430 760 500 {}
N 170 250 380 250 {}
N 160 250 170 250 {}
N 170 160 170 250 {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 120 170 120 220 {}
N 120 170 130 170 {}
N 130 160 130 170 {}
N 130 160 170 160 {}
N 120 140 120 160 {}
N 120 160 130 160 {}
N 90 110 120 110 {}
N 90 110 90 160 {}
N 90 160 120 160 {}
N 710 110 720 110 {}
N 710 110 710 270 {}
N 500 270 710 270 {}
N 800 250 820 250 {}
N 820 250 840 250 {}
N 820 190 820 250 {}
N 760 190 820 190 {}
N 760 140 760 190 {}
N 760 290 760 360 {}
N 760 210 760 220 {}
N 730 210 760 210 {}
N 730 210 730 290 {}
N 730 290 760 290 {}
N 760 280 760 290 {}
N 760 70 760 80 {}
N 120 70 120 80 {}
N 760 560 760 570 {}
N 120 280 120 290 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_opin.sym} 840 250 0 1 {name=n2s_p5 lab=vref sim_pinnumber=2}
C {n2s_nmos4.sym} 160 80 0 1 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 380 220 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_npn.sym} 800 220 0 1 {name=Q1 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 750 360 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 750 500 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 120 290 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 760 570 0 0 {name=n2s_r4 lab=0}
C {n2s_note.sym} 92 622 0 0 {name=n2s_t6 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n7 lab=net1}
C {n2s_lab.sym} 760 290 0 0 {name=n2s_n8 lab=net4}
C {n2s_lab.sym} 760 430 0 0 {name=n2s_n9 lab=net5}
C {n2s_note_net.sym} 594 257 0 0 {name=n2s_t10 txt=net3}
