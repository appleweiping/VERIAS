v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 590 400 590 {}
N 400 590 400 600 {}
N 400 580 400 590 {}
N 400 520 560 520 {}
N 240 520 400 520 {}
N 400 450 400 480 {}
N 400 450 460 450 {}
N 340 450 400 450 {}
N 520 450 560 450 {}
N 240 450 280 450 {}
N 560 450 560 460 {}
N 560 440 560 450 {}
N 240 450 240 460 {}
N 240 440 240 450 {}
N 490 360 560 360 {}
N 490 350 490 360 {}
N 240 360 310 360 {}
N 310 350 310 360 {}
N 560 360 560 380 {}
N 560 320 560 360 {}
N 240 360 240 380 {}
N 240 320 240 360 {}
N 400 290 400 330 {}
N 490 290 520 290 {}
N 460 290 490 290 {}
N 310 290 340 290 {}
N 280 290 310 290 {}
N 560 220 560 260 {}
N 240 220 240 260 {}
N 400 150 400 190 {}
N 400 190 520 190 {}
N 280 190 400 190 {}
N 560 140 640 140 {}
N 160 140 240 140 {}
N 560 140 560 160 {}
N 560 120 560 140 {}
N 240 140 240 160 {}
N 240 120 240 140 {}
N 160 50 240 50 {}
N 560 40 560 60 {}
N 240 50 240 60 {}
N 240 40 240 50 {}
C {n2s_vdd_pin.sym} 240 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 400 600 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 160 140 0 0 {name=n2s_p5 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 640 140 0 1 {name=n2s_p6 lab=VOUT2 sim_pinnumber=4}
C {n2s_iopin.sym} 400 330 0 0 {name=n2s_p8 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 400 150 0 0 {name=n2s_p7 lab=VB2 sim_pinnumber=6}
C {n2s_iopin.sym} 400 480 0 0 {name=n2s_p9 lab=VCONT1 sim_pinnumber=7}
C {n2s_vdd.sym} 560 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_ind_v__t1.sym} 230 60 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 550 60 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 280 160 0 1 {name=Q2 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 520 160 0 0 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 280 260 0 1 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 520 260 0 0 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_cap_v__t1.sym} 300 290 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 480 290 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 400 280 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 460 280 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 230 380 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 550 380 0 0 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 230 460 0 0 {name=L6 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 550 460 0 0 {name=L7 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 340 440 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 460 440 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 390 520 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_lab.sym} 160 50 0 0 {name=n2s_n4 lab=VDD}
C {n2s_lab.sym} 340 590 0 0 {name=n2s_n10 lab=VSS}
