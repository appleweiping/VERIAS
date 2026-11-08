v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1000 370 1000 410 {}
N 900 300 1000 300 {}
N 900 250 900 300 {}
N 1000 300 1000 310 {}
N 1000 290 1000 300 {}
N 1000 220 1000 230 {}
N 1000 210 1000 220 {}
N 940 220 1000 220 {}
N 900 180 900 190 {}
N 900 180 960 180 {}
N 800 180 900 180 {}
N 780 640 900 640 {}
N 900 640 900 660 {}
N 900 560 900 640 {}
N 830 530 860 530 {}
N 800 530 830 530 {}
N 800 480 800 530 {}
N 900 440 900 500 {}
N 900 440 960 440 {}
N 900 370 900 440 {}
N 800 370 900 370 {}
N 800 370 800 420 {}
N 800 340 800 370 {}
N 800 290 800 340 {}
N 720 340 800 340 {}
N 720 260 720 280 {}
N 720 260 760 260 {}
N 680 200 680 300 {}
N 720 200 800 200 {}
N 680 200 720 200 {}
N 800 200 800 230 {}
N 800 180 800 200 {}
N 800 160 800 180 {}
N 640 170 700 170 {}
N 700 130 700 170 {}
N 700 130 760 130 {}
N 680 130 700 130 {}
N 640 170 640 180 {}
N 640 160 640 170 {}
N 640 250 640 260 {}
N 640 240 640 250 {}
N 580 250 640 250 {}
N 580 250 580 290 {}
N 580 290 600 290 {}
N 560 290 580 290 {}
N 520 320 520 330 {}
N 520 200 540 200 {}
N 520 200 520 260 {}
N 520 160 520 200 {}
N 560 130 580 130 {}
N 740 450 740 610 {}
N 680 360 680 450 {}
N 740 450 760 450 {}
N 680 450 740 450 {}
N 400 450 680 450 {}
N 400 450 400 460 {}
N 400 400 400 450 {}
N 400 520 400 580 {}
N 200 520 200 580 {}
N 280 490 280 580 {}
N 300 460 300 490 {}
N 300 490 360 490 {}
N 280 490 300 490 {}
N 240 490 280 490 {}
N 200 430 260 430 {}
N 200 430 200 460 {}
N 200 400 200 430 {}
N 340 370 360 370 {}
N 240 370 260 370 {}
N 400 280 400 340 {}
N 200 280 200 340 {}
N 360 130 360 190 {}
N 360 130 380 130 {}
N 340 130 360 130 {}
N 300 160 300 190 {}
N 400 190 400 220 {}
N 360 190 400 190 {}
N 300 190 360 190 {}
N 200 190 300 190 {}
N 200 190 200 220 {}
N 460 40 460 250 {}
N 440 250 460 250 {}
N 100 250 160 250 {}
N 900 720 900 740 {}
N 1000 470 1000 490 {}
N 740 670 740 690 {}
N 830 590 830 610 {}
N 640 320 640 340 {}
N 520 390 520 410 {}
N 400 640 400 660 {}
N 280 640 280 660 {}
N 200 640 200 660 {}
N 60 760 80 760 {}
N 60 40 80 40 {}
N 1000 130 1000 150 {}
N 300 380 300 400 {}
N 800 80 800 100 {}
N 640 80 640 100 {}
N 520 80 520 100 {}
N 300 80 300 100 {}
C {n2s_gnd_named_pin.sym} 200 660 0 0 {name=n2s_p8 lab=VEE sim_pinnumber=1}
C {n2s_vdd_pin.sym} 300 80 0 0 {name=n2s_p1 lab=VCC sim_pinnumber=2}
C {n2s_iopin.sym} 100 250 0 0 {name=n2s_p18 lab=vin sim_pinnumber=3}
C {n2s_iopin.sym} 460 40 0 0 {name=n2s_p19 lab=vip sim_pinnumber=4}
C {n2s_npn.sym} 160 220 0 0 {name=Q15 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 440 220 0 1 {name=Q17 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 240 340 0 1 {name=Q7 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 360 340 0 0 {name=Q4 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 240 460 0 1 {name=Q19 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 360 460 0 0 {name=Q16 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 260 400 0 0 {name=Q18 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 340 100 0 1 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 190 580 0 0 {name=R8 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 580 0 0 {name=R10 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 390 580 0 0 {name=R11 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 560 100 0 1 {name=Q6 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 560 260 0 1 {name=Q13 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 510 330 0 0 {name=R9 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 680 100 0 1 {name=Q5 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 630 180 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 600 260 0 0 {name=Q12 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 670 300 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 200 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 710 280 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 760 100 0 0 {name=Q3 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 760 230 0 0 {name=Q8 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 760 420 0 0 {name=Q20 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 780 610 0 1 {name=Q14 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 820 530 0 0 {name=R7 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 860 500 0 0 {name=Q11 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 890 660 0 0 {name=R6 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 940 190 0 1 {name=Q9 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn.sym} 960 150 0 0 {name=Q10 model=npn format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 990 230 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 990 310 0 0 {name=R5 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 960 410 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 520 80 0 0 {name=n2s_r2 lab=VCC}
C {n2s_vdd.sym} 640 80 0 0 {name=n2s_r3 lab=VCC}
C {n2s_vdd.sym} 800 80 0 0 {name=n2s_r4 lab=VCC}
C {n2s_vdd.sym} 300 380 0 0 {name=n2s_r5 lab=VCC}
C {n2s_vdd.sym} 1000 130 0 0 {name=n2s_r6 lab=VCC}
C {n2s_vdd.sym} 80 40 0 0 {name=n2s_r7 lab=VCC}
C {n2s_gnd_named.sym} 280 660 0 0 {name=n2s_r9 lab=VEE}
C {n2s_gnd_named.sym} 400 660 0 0 {name=n2s_r10 lab=VEE}
C {n2s_gnd_named.sym} 520 410 0 0 {name=n2s_r11 lab=VEE}
C {n2s_gnd_named.sym} 640 340 0 0 {name=n2s_r12 lab=VEE}
C {n2s_gnd_named.sym} 830 610 0 0 {name=n2s_r13 lab=VEE}
C {n2s_gnd_named.sym} 740 690 0 0 {name=n2s_r14 lab=VEE}
C {n2s_gnd_named.sym} 1000 490 0 0 {name=n2s_r15 lab=VEE}
C {n2s_gnd_named.sym} 900 740 0 0 {name=n2s_r16 lab=VEE}
C {n2s_gnd_named.sym} 80 760 0 0 {name=n2s_r17 lab=VEE}
C {n2s_lab.sym} 60 40 0 0 {name=n2s_n20 lab=VCC}
C {n2s_lab.sym} 60 760 0 0 {name=n2s_n21 lab=VEE}
C {n2s_lab.sym} 260 370 0 0 {name=n2s_n22 lab=net28}
C {n2s_lab.sym} 340 370 0 0 {name=n2s_n23 lab=net28}
C {n2s_lab.sym} 540 200 0 0 {name=n2s_n24 lab=net28}
C {n2s_lab.sym} 380 130 0 0 {name=n2s_n25 lab=net32}
C {n2s_lab.sym} 580 130 0 0 {name=n2s_n26 lab=net32}
