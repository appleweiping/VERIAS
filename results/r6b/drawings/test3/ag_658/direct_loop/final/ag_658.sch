v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 520 160 540 {}
N 320 520 320 540 {}
N 160 540 320 540 {}
N 60 540 160 540 {}
N 320 440 320 460 {}
N 160 440 160 460 {}
N 380 410 380 430 {}
N 360 410 380 410 {}
N 60 410 120 410 {}
N 320 360 320 380 {}
N 360 340 360 360 {}
N 320 360 360 360 {}
N 300 360 320 360 {}
N 300 340 300 360 {}
N 160 360 160 380 {}
N 180 340 180 360 {}
N 160 360 180 360 {}
N 120 360 160 360 {}
N 120 340 120 360 {}
N 360 260 360 280 {}
N 300 260 300 280 {}
N 180 260 180 280 {}
N 120 260 120 280 {}
N 240 230 240 370 {}
N 240 230 260 230 {}
N 220 230 240 230 {}
N 400 230 420 230 {}
N 60 230 80 230 {}
N 360 140 440 140 {}
N 180 170 360 170 {}
N 180 170 180 200 {}
N 360 170 360 200 {}
N 360 140 360 170 {}
N 360 120 360 140 {}
N 300 140 300 200 {}
N 120 140 300 140 {}
N 60 140 120 140 {}
N 120 140 120 200 {}
N 120 120 120 140 {}
C {n2s_vdd_pin.sym} 120 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 380 430 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 410 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 240 370 0 0 {name=n2s_p7 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 440 140 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 60 140 0 0 {name=n2s_p4 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 60 230 0 0 {name=n2s_p6 lab=VB1 sim_pinnumber=7}
C {n2s_iopin.sym} 60 540 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=8}
C {n2s_vdd.sym} 360 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_res_v__t1.sym} 110 60 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 350 60 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 80 200 0 0 {name=Q4 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 220 200 0 1 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 260 200 0 0 {name=Q2 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 400 200 0 1 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 110 280 0 0 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 170 280 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 290 280 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 350 280 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 120 380 0 0 {name=Q5 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 360 380 0 1 {name=Q6 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 150 460 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 310 460 0 0 {name=R8 model=resistor format="@name @@p @@n @model"}
C {n2s_lab.sym} 420 230 0 0 {name=n2s_n10 lab=VB1}
