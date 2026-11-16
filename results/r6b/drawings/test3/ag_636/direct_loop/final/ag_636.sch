v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 460 100 460 {}
N 230 100 260 100 {}
N 600 300 620 300 {}
N 660 330 700 330 {}
N 620 380 620 400 {}
N 620 360 620 380 {}
N 570 380 620 380 {}
N 570 330 570 380 {}
N 500 330 570 330 {}
N 520 430 580 430 {}
N 500 430 520 430 {}
N 520 380 520 430 {}
N 460 380 520 380 {}
N 460 280 700 280 {}
N 380 280 380 400 {}
N 380 280 460 280 {}
N 460 380 460 400 {}
N 460 360 460 380 {}
N 460 280 460 300 {}
N 460 260 460 280 {}
N 460 180 460 200 {}
N 460 160 460 180 {}
N 320 230 420 230 {}
N 300 230 320 230 {}
N 400 130 400 180 {}
N 400 180 460 180 {}
N 400 130 420 130 {}
N 300 130 400 130 {}
N 320 230 320 280 {}
N 260 280 320 280 {}
N 260 380 260 400 {}
N 260 360 260 380 {}
N 260 280 260 300 {}
N 260 260 260 280 {}
N 260 160 260 200 {}
N 200 380 200 430 {}
N 200 380 260 380 {}
N 200 430 220 430 {}
N 140 430 200 430 {}
N 100 380 150 380 {}
N 150 330 150 380 {}
N 150 330 220 330 {}
N 100 380 100 400 {}
N 100 360 100 380 {}
N 100 270 100 300 {}
N 30 270 100 270 {}
N 30 330 60 330 {}
C {n2s_vdd_pin.sym} 260 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 460 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 700 330 0 1 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 30 330 0 0 {name=n2s_p8 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 700 280 0 1 {name=n2s_p12 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 30 270 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=6}
C {n2s_pnp__t1.sym} 60 300 0 0 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 140 400 0 1 {name=Q9 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 300 100 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 300 200 0 1 {name=Q5 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 220 300 0 0 {name=Q11 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 220 400 0 0 {name=Q10 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 370 400 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 420 100 0 0 {name=Q3 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 420 200 0 0 {name=Q4 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 500 300 0 1 {name=Q6 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 500 400 0 1 {name=Q7 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 580 400 0 0 {name=Q8 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 660 300 0 1 {name=Q2 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 260 460 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 380 460 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 460 460 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 620 460 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 230 100 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 70 460 0 0 {name=n2s_n11 lab=VSS}
C {n2s_lab.sym} 60 270 0 0 {name=n2s_n14 lab=IB1}
C {n2s_lab.sym} 600 300 0 0 {name=n2s_n15 lab=IB1}
