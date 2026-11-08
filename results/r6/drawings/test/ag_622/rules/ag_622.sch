v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 180 110 {}
N 420 140 420 150 {}
N 180 110 390 110 {}
N 390 110 390 150 {}
N 390 150 420 150 {}
N 470 110 680 110 {}
N 470 110 470 150 {}
N 420 150 470 150 {}
N 180 60 180 110 {}
N 120 60 180 60 {}
N 120 60 120 80 {}
N 120 140 120 310 {}
N 70 310 120 310 {}
N 70 310 70 350 {}
N 70 350 80 350 {}
N 120 310 120 320 {}
N 720 140 720 320 {}
N 720 70 720 80 {}
N 720 70 740 70 {}
N 740 70 740 80 {}
N 740 80 760 80 {}
N 720 380 720 390 {}
N 120 380 120 390 {}
N 420 70 420 80 {}
N 100 380 100 390 {}
N 700 140 700 150 {}
N 140 140 140 150 {}
C {n2s_vdd_pin.sym} 420 70 0 0 {name=p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 390 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 760 80 0 1 {name=p7 lab=IOUT1 sim_pinnumber=3}
C {n2s_npn4.sym} 160 80 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 80 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 80 320 0 0 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 320 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=r2 lab=0}
C {n2s_gnd.sym} 700 150 0 0 {name=r3 lab=0}
C {n2s_lab_below.sym} 100 390 0 1 {name=n5 lab=0}
C {n2s_gnd_named.sym} 720 390 0 0 {name=r6 lab=VSS}
