v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 110 400 110 {}
N 390 110 390 180 {}
N 170 180 390 180 {}
N 160 110 170 110 {}
N 170 110 170 180 {}
N 170 180 170 320 {}
N 120 320 170 320 {}
N 120 320 120 360 {}
N 390 390 400 390 {}
N 390 350 390 390 {}
N 390 350 440 350 {}
N 600 350 600 360 {}
N 440 350 600 350 {}
N 320 390 340 390 {}
N 340 390 390 390 {}
N 320 250 340 250 {}
N 340 250 340 390 {}
N 440 350 440 360 {}
N 120 70 120 80 {}
N 120 70 280 70 {}
N 440 60 440 80 {}
N 280 60 440 60 {}
N 280 60 280 70 {}
N 280 70 280 80 {}
N 110 70 120 70 {}
N 110 70 110 80 {}
N 80 80 110 80 {}
N 240 280 260 280 {}
N 260 280 260 290 {}
N 250 430 280 430 {}
N 250 290 250 430 {}
N 250 290 260 290 {}
N 260 290 280 290 {}
N 280 280 280 290 {}
N 280 420 280 430 {}
N 280 430 280 440 {}
N 280 440 440 440 {}
N 440 420 440 440 {}
N 120 200 120 220 {}
N 120 140 120 200 {}
N 50 390 80 390 {}
N 50 200 50 390 {}
N 50 200 120 200 {}
N 440 160 440 220 {}
N 440 140 440 160 {}
N 370 160 440 160 {}
N 370 110 370 160 {}
N 320 110 370 110 {}
N 280 140 280 160 {}
N 280 160 320 160 {}
N 480 250 520 250 {}
N 40 250 80 250 {}
N 280 350 280 360 {}
N 440 280 440 290 {}
N 120 280 120 290 {}
N 280 210 280 220 {}
N 600 420 600 430 {}
N 120 420 120 430 {}
C {n2s_iopin.sym} 320 160 0 1 {name=p7 lab=Vout sim_pinnumber=1}
C {n2s_iopin.sym} 80 80 0 0 {name=p5 lab=_5V sim_pinnumber=2}
C {n2s_iopin.sym} 240 280 0 0 {name=p6 lab=_m5V sim_pinnumber=3}
C {n2s_iopin.sym} 520 250 0 1 {name=p4 lab=V_p sim_pinnumber=4}
C {n2s_iopin.sym} 40 250 0 0 {name=p3 lab=V_m sim_pinnumber=5}
C {n2s_pnp.sym} 160 80 0 1 {name=Q4 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 320 80 0 1 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 400 80 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 80 220 0 0 {name=Q9 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 320 220 0 1 {name=Q5 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 480 220 0 1 {name=Q8 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 80 360 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 320 360 0 1 {name=Q7 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 400 360 0 0 {name=Q6 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 590 360 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 120 430 0 0 {name=r2 lab=0}
C {n2s_gnd.sym} 600 430 0 0 {name=r3 lab=0}
C {n2s_lab.sym} 280 210 0 0 {name=n8 lab=Vout}
C {n2s_lab.sym} 120 290 0 0 {name=n9 lab=net3}
C {n2s_lab.sym} 440 290 0 0 {name=n10 lab=net3}
C {n2s_lab.sym} 280 350 0 0 {name=n11 lab=net3}
C {n2s_lab.sym} 340 390 0 0 {name=n12 lab=net5}
C {n2s_lab.sym} 170 180 0 0 {name=n13 lab=net1}
C {n2s_lab.sym} 120 200 0 0 {name=n14 lab=net2}
C {n2s_lab.sym} 440 160 0 0 {name=n15 lab=net4}
