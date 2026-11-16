v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 310 80 310 {}
N 70 270 70 310 {}
N 70 270 120 270 {}
N 120 270 120 280 {}
N 120 150 120 270 {}
N 40 150 120 150 {}
N 120 140 120 150 {}
N 220 140 220 150 {}
N 220 150 300 150 {}
N 220 150 220 180 {}
N 220 260 220 280 {}
N 220 260 270 260 {}
N 270 260 270 310 {}
N 260 310 270 310 {}
N 220 240 220 260 {}
N 220 340 220 350 {}
N 120 340 120 350 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 350 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p5 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 300 150 0 1 {name=n2s_p6 lab=VOUT2 sim_pinnumber=4}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 230 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 210 180 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 80 280 0 0 {name=Q0 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 260 280 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 220 350 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 220 260 0 0 {name=n2s_n7 lab=net03}
