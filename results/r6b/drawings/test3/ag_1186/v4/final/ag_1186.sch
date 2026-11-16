v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 610 500 610 {}
N 500 580 500 610 {}
N 120 610 310 610 {}
N 120 580 120 610 {}
N 310 610 310 620 {}
N 160 210 310 210 {}
N 310 210 460 210 {}
N 310 190 310 210 {}
N 500 340 500 370 {}
N 450 370 500 370 {}
N 450 370 450 450 {}
N 410 450 450 450 {}
N 410 440 410 450 {}
N 500 370 500 380 {}
N 120 340 120 370 {}
N 120 370 170 370 {}
N 170 370 170 450 {}
N 170 450 210 450 {}
N 210 440 210 450 {}
N 120 370 120 380 {}
N 310 510 380 510 {}
N 240 510 310 510 {}
N 310 490 310 510 {}
N 240 310 310 310 {}
N 310 310 380 310 {}
N 310 290 310 310 {}
N 500 440 500 510 {}
N 440 510 500 510 {}
N 500 510 500 520 {}
N 120 440 120 510 {}
N 120 510 180 510 {}
N 120 510 120 520 {}
N 450 310 460 310 {}
N 450 310 450 340 {}
N 410 340 450 340 {}
N 410 340 410 380 {}
N 440 310 450 310 {}
N 170 310 180 310 {}
N 160 310 170 310 {}
N 170 310 170 340 {}
N 170 340 210 340 {}
N 210 340 210 380 {}
N 500 140 500 150 {}
N 500 150 570 150 {}
N 500 150 500 180 {}
N 120 150 120 180 {}
N 120 140 120 150 {}
N 50 150 120 150 {}
N 500 240 500 280 {}
N 120 240 120 280 {}
N 310 680 310 690 {}
N 500 70 500 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 310 690 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 50 150 0 0 {name=n2s_p7 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 570 150 0 1 {name=n2s_p8 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 310 290 0 0 {name=n2s_p4 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 310 190 0 0 {name=n2s_p5 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 310 490 0 0 {name=n2s_p6 lab=VCONT1 sim_pinnumber=7}
C {n2s_ind_v__t1.sym} 110 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 510 80 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 160 180 0 1 {name=Q2 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 460 180 0 0 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 160 280 0 1 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_ind_h__t1.sym} 240 300 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 440 300 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 460 280 0 0 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_ind_v__t1.sym} 110 380 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 200 380 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 420 380 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 510 380 0 1 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 110 520 0 0 {name=L6 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 240 500 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 380 500 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 510 520 0 1 {name=L7 model=inductor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 300 620 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 500 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 120 510 0 0 {name=n2s_n9 lab=net16}
C {n2s_lab.sym} 120 370 0 0 {name=n2s_n10 lab=net17}
C {n2s_lab.sym} 310 610 0 1 {name=n2s_n11 lab=net19}
C {n2s_lab.sym} 500 510 0 0 {name=n2s_n12 lab=net21}
C {n2s_lab.sym} 500 370 0 0 {name=n2s_n13 lab=net22}
C {n2s_note_net.sym} 176 327 0 0 {name=n2s_t14 txt=net18}
C {n2s_note_net.sym} 416 327 0 0 {name=n2s_t15 txt=net20}
C {n2s_note_net.sym} 125 256 0 0 {name=n2s_t16 txt=net25}
C {n2s_note_net.sym} 505 256 0 0 {name=n2s_t17 txt=net26}
