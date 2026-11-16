v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 210 180 210 {}
N 120 150 120 210 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 120 210 120 260 {}
N 240 210 300 210 {}
N 300 210 300 260 {}
N 300 140 300 150 {}
N 300 150 380 150 {}
N 300 150 300 210 {}
N 300 390 300 440 {}
N 300 320 300 390 {}
N 240 390 300 390 {}
N 120 390 180 390 {}
N 120 390 120 440 {}
N 120 320 120 390 {}
N 340 290 380 290 {}
N 40 290 80 290 {}
N 300 500 300 510 {}
N 120 500 120 510 {}
N 300 70 300 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 510 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 380 290 0 1 {name=n2s_p6 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 380 150 0 1 {name=n2s_p7 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p8 lab=VOUT2 sim_pinnumber=6}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 310 80 0 1 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 180 200 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 80 260 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 340 260 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_h__t1.sym} 240 380 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 440 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 310 440 0 1 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 300 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 300 510 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 120 390 0 0 {name=n2s_n9 lab=net7}
C {n2s_lab.sym} 300 390 0 0 {name=n2s_n10 lab=net9}
