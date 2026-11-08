v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 30 600 50 600 {}
N 30 80 100 80 {}
N 60 350 100 350 {}
N 100 350 100 370 {}
N 150 440 150 490 {}
N 100 440 150 440 {}
N 100 440 100 460 {}
N 100 430 100 440 {}
N 440 490 480 490 {}
N 440 490 440 580 {}
N 150 580 440 580 {}
N 150 490 150 580 {}
N 150 490 260 490 {}
N 140 490 150 490 {}
N 520 350 600 350 {}
N 520 350 520 460 {}
N 520 250 520 350 {}
N 440 310 600 310 {}
N 30 310 160 310 {}
N 300 370 300 460 {}
N 400 340 400 370 {}
N 300 370 400 370 {}
N 200 370 300 370 {}
N 200 340 200 370 {}
N 400 220 480 220 {}
N 200 210 260 210 {}
N 400 220 400 280 {}
N 400 160 400 220 {}
N 200 210 200 280 {}
N 200 160 200 210 {}
N 300 130 300 180 {}
N 300 130 360 130 {}
N 240 130 300 130 {}
C {n2s_iopin.sym} 600 350 0 1 {name=n2s_p13 lab=Vout sim_pinnumber=1}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=_5V sim_pinnumber=2}
C {n2s_gnd_named_pin.sym} 100 520 0 0 {name=n2s_p5 lab=_m5V sim_pinnumber=3}
C {n2s_iopin.sym} 600 310 0 1 {name=n2s_p12 lab=V_p sim_pinnumber=4}
C {n2s_iopin.sym} 30 310 0 0 {name=n2s_p11 lab=V_m sim_pinnumber=5}
C {n2s_pnp.sym} 240 100 0 1 {name=Q4 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 360 100 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 260 180 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 160 280 0 0 {name=Q9 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 440 280 0 1 {name=Q8 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 260 460 0 0 {name=Q7 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 140 460 0 1 {name=Q6 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 90 370 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 480 190 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 480 460 0 0 {name=Q5 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=_5V}
C {n2s_vdd.sym} 520 190 0 0 {name=n2s_r3 lab=_5V}
C {n2s_vdd.sym} 100 80 0 0 {name=n2s_r4 lab=_5V}
C {n2s_gnd_named.sym} 300 520 0 0 {name=n2s_r6 lab=_m5V}
C {n2s_gnd_named.sym} 520 520 0 0 {name=n2s_r7 lab=_m5V}
C {n2s_gnd_named.sym} 50 600 0 0 {name=n2s_r8 lab=_m5V}
C {n2s_gnd.sym} 300 240 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 60 350 0 0 {name=n2s_r10 lab=0}
C {n2s_lab.sym} 30 80 0 0 {name=n2s_n14 lab=_5V}
C {n2s_lab.sym} 30 600 0 0 {name=n2s_n15 lab=_m5V}
