v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 220 180 220 {}
N 180 150 180 220 {}
N 180 150 700 150 {}
N 700 150 700 220 {}
N 700 220 800 220 {}
N 160 220 170 220 {}
N 120 270 120 300 {}
N 120 250 120 270 {}
N 170 220 170 270 {}
N 120 270 170 270 {}
N 840 160 840 190 {}
N 840 140 840 160 {}
N 790 110 800 110 {}
N 790 160 840 160 {}
N 790 110 790 160 {}
N 160 110 790 110 {}
N 160 330 400 330 {}
N 400 330 400 410 {}
N 400 250 400 330 {}
N 560 330 800 330 {}
N 560 250 560 330 {}
N 560 330 560 410 {}
N 840 250 840 290 {}
N 840 290 980 290 {}
N 980 290 980 400 {}
N 980 400 980 410 {}
N 840 290 840 300 {}
N 980 400 1060 400 {}
N 360 180 400 180 {}
N 400 180 560 180 {}
N 560 180 560 190 {}
N 400 180 400 190 {}
N 170 440 360 440 {}
N 160 440 170 440 {}
N 170 390 170 440 {}
N 120 390 170 390 {}
N 120 390 120 410 {}
N 120 360 120 390 {}
N 790 440 800 440 {}
N 840 360 840 390 {}
N 790 390 790 440 {}
N 790 390 840 390 {}
N 840 390 840 410 {}
N 600 440 790 440 {}
N 120 140 120 190 {}
N 320 220 360 220 {}
N 600 220 640 220 {}
N 980 470 980 480 {}
N 840 470 840 480 {}
N 560 470 560 480 {}
N 400 470 400 480 {}
N 120 470 120 480 {}
N 840 70 840 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 480 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 640 220 0 1 {name=n2s_p9 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 320 220 0 0 {name=n2s_p10 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 1060 400 0 1 {name=n2s_p11 lab=VOUT1 sim_pinnumber=5}
C {n2s_ipin.sym} 360 180 0 0 {name=n2s_p8 lab=IB1 sim_pinnumber=6}
C {n2s_pnp__t1.sym} 160 80 0 1 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 800 80 0 0 {name=Q3 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 160 190 0 1 {name=Q5 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 360 190 0 0 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 600 190 0 1 {name=Q2 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 800 190 0 0 {name=Q4 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 160 300 0 1 {name=Q11 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 800 300 0 0 {name=Q6 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 160 410 0 1 {name=Q10 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 360 410 0 0 {name=Q9 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 600 410 0 1 {name=Q8 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 800 410 0 0 {name=Q7 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 970 410 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 840 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 400 480 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 560 480 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 840 480 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 980 480 0 0 {name=n2s_r7 lab=VSS}
C {n2s_lab.sym} 790 440 0 1 {name=n2s_n12 lab=net02}
C {n2s_lab.sym} 120 390 0 0 {name=n2s_n13 lab=net07}
C {n2s_lab.sym} 790 110 0 1 {name=n2s_n14 lab=net4}
C {n2s_lab.sym} 120 270 0 0 {name=n2s_n15 lab=net8}
C {n2s_lab.sym} 560 330 0 0 {name=n2s_n16 lab=net14}
C {n2s_lab.sym} 400 330 0 0 {name=n2s_n17 lab=net15}
C {n2s_note_net.sym} 125 161 0 0 {name=n2s_t18 txt=net9}
