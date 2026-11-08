v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 620 440 630 {}
N 440 620 760 620 {}
N 760 420 760 620 {}
N 440 630 440 640 {}
N 120 630 440 630 {}
N 120 420 120 630 {}
N 440 490 440 500 {}
N 440 480 440 490 {}
N 440 480 600 480 {}
N 600 420 600 480 {}
N 280 490 440 490 {}
N 280 420 280 490 {}
N 600 280 600 340 {}
N 600 340 600 360 {}
N 600 340 650 340 {}
N 650 340 650 390 {}
N 650 390 720 390 {}
N 640 390 650 390 {}
N 280 280 280 340 {}
N 230 340 280 340 {}
N 230 340 230 390 {}
N 230 390 240 390 {}
N 160 390 230 390 {}
N 280 340 280 360 {}
N 640 110 840 110 {}
N 50 110 240 110 {}
N 760 280 760 350 {}
N 760 350 760 360 {}
N 760 350 770 350 {}
N 770 350 770 360 {}
N 770 360 840 360 {}
N 120 280 120 290 {}
N 50 280 90 280 {}
N 90 280 90 290 {}
N 90 290 120 290 {}
N 120 290 120 360 {}
N 280 140 280 220 {}
N 600 140 600 220 {}
N 440 700 440 710 {}
N 440 560 440 570 {}
N 760 210 760 220 {}
N 120 210 120 220 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 740 420 740 430 {}
N 620 420 620 430 {}
N 260 420 260 430 {}
N 140 420 140 430 {}
N 620 140 620 150 {}
N 260 140 260 150 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 570 0 0 {name=p11 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 110 0 0 {name=p15 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 110 0 1 {name=p16 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 50 280 0 0 {name=p13 lab=IOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 840 360 0 1 {name=p14 lab=IOUT2 sim_pinnumber=6}
C {n2s_npn4.sym} 240 80 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 640 80 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 110 220 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 270 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 610 220 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 770 220 0 1 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 360 0 1 {name=Q5 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 240 360 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 640 360 0 1 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 720 360 0 0 {name=Q4 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 430 500 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 430 640 0 0 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 260 150 0 0 {name=r6 lab=0}
C {n2s_vdd.sym} 600 70 0 0 {name=r7 lab=VDD}
C {n2s_gnd.sym} 620 150 0 0 {name=r8 lab=0}
C {n2s_vdd.sym} 120 210 0 0 {name=r9 lab=VDD}
C {n2s_vdd.sym} 760 210 0 0 {name=r10 lab=VDD}
C {n2s_gnd.sym} 140 430 0 0 {name=r11 lab=0}
C {n2s_gnd.sym} 260 430 0 0 {name=r12 lab=0}
C {n2s_gnd.sym} 620 430 0 0 {name=r13 lab=0}
C {n2s_gnd.sym} 740 430 0 0 {name=r14 lab=0}
C {n2s_gnd_named.sym} 440 710 0 0 {name=r15 lab=VSS}
C {n2s_lab.sym} 230 390 0 0 {name=n17 lab=net030}
C {n2s_lab.sym} 600 340 0 0 {name=n18 lab=net036}
C {n2s_lab.sym} 440 490 0 0 {name=n19 lab=net02}
C {n2s_lab.sym} 440 630 0 0 {name=n20 lab=net033}
C {n2s_note_net.sym} 605 176 0 0 {name=t21 txt=net012}
C {n2s_note_net.sym} 285 176 0 0 {name=t22 txt=net013}
