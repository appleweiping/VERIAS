v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 570 160 570 {}
N 120 570 120 590 {}
N 160 410 160 570 {}
N 120 410 160 410 {}
N 120 410 120 420 {}
N 670 620 680 620 {}
N 160 620 180 620 {}
N 160 570 180 570 {}
N 180 570 180 620 {}
N 180 620 670 620 {}
N 670 620 670 690 {}
N 670 690 770 690 {}
N 770 620 770 690 {}
N 770 620 1280 620 {}
N 110 660 120 660 {}
N 110 650 110 660 {}
N 80 650 110 650 {}
N 720 650 720 660 {}
N 120 660 120 670 {}
N 120 670 720 670 {}
N 720 660 720 670 {}
N 120 650 120 660 {}
N 720 660 1320 660 {}
N 1320 650 1320 660 {}
N 480 80 510 80 {}
N 510 70 510 80 {}
N 510 70 520 70 {}
N 520 70 520 80 {}
N 520 70 920 70 {}
N 1320 60 1320 80 {}
N 920 60 1320 60 {}
N 920 60 920 70 {}
N 920 70 920 80 {}
N 960 110 1280 110 {}
N 960 110 960 150 {}
N 920 150 960 150 {}
N 920 140 920 150 {}
N 920 150 920 420 {}
N 1320 580 1320 590 {}
N 1320 140 1320 580 {}
N 1320 580 1340 580 {}
N 1340 580 1340 590 {}
N 1340 590 1390 590 {}
N 920 480 920 560 {}
N 720 560 920 560 {}
N 720 560 720 570 {}
N 720 570 720 590 {}
N 520 480 520 570 {}
N 520 570 720 570 {}
N 560 110 720 110 {}
N 720 110 880 110 {}
N 720 110 720 250 {}
N 520 280 680 280 {}
N 520 280 520 420 {}
N 520 140 520 280 {}
N 50 450 90 450 {}
N 90 390 90 450 {}
N 90 390 470 390 {}
N 470 390 470 450 {}
N 470 450 480 450 {}
N 960 450 1000 450 {}
N 120 480 120 490 {}
N 720 310 720 320 {}
C {n2s_opin.sym} 1390 590 0 1 {name=p5 lab=Vout sim_pinnumber=1}
C {n2s_iopin.sym} 480 80 0 0 {name=p6 lab=_5V sim_pinnumber=2}
C {n2s_iopin.sym} 80 650 0 0 {name=p7 lab=_m5V sim_pinnumber=3}
C {n2s_ipin.sym} 1000 450 0 1 {name=p4 lab=V_p sim_pinnumber=4}
C {n2s_ipin.sym} 50 450 0 0 {name=p3 lab=V_m sim_pinnumber=5}
C {n2s_pnp.sym} 560 80 0 1 {name=Q4 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 880 80 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 1280 80 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 680 250 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 420 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 480 420 0 0 {name=Q9 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 960 420 0 1 {name=Q8 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 160 590 0 1 {name=Q6 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 680 590 0 0 {name=Q7 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 1280 590 0 0 {name=Q5 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 720 320 0 0 {name=r2 lab=0}
C {n2s_gnd.sym} 120 490 0 0 {name=r3 lab=0}
C {n2s_lab.sym} 160 570 0 0 {name=n8 lab=net5}
C {n2s_lab.sym} 720 110 0 0 {name=n9 lab=net1}
C {n2s_lab.sym} 520 280 0 0 {name=n10 lab=net2}
C {n2s_lab.sym} 720 570 0 0 {name=n11 lab=net3}
C {n2s_lab.sym} 920 150 0 0 {name=n12 lab=net4}
