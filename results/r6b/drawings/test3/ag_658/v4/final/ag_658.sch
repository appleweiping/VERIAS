v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 180 310 220 {}
N 310 180 660 180 {}
N 660 180 660 220 {}
N 660 150 660 180 {}
N 660 150 740 150 {}
N 660 140 660 150 {}
N 470 200 470 220 {}
N 120 200 470 200 {}
N 120 200 120 220 {}
N 120 150 120 200 {}
N 40 150 120 150 {}
N 120 140 120 150 {}
N 220 700 220 710 {}
N 220 710 560 710 {}
N 560 700 560 710 {}
N 180 710 220 710 {}
N 560 490 560 500 {}
N 660 420 660 490 {}
N 560 490 660 490 {}
N 470 420 470 490 {}
N 470 490 560 490 {}
N 310 420 310 490 {}
N 220 490 310 490 {}
N 120 490 220 490 {}
N 120 420 120 490 {}
N 220 490 220 500 {}
N 350 250 400 250 {}
N 400 250 430 250 {}
N 400 210 400 250 {}
N 390 210 400 210 {}
N 70 530 180 530 {}
N 220 560 220 640 {}
N 470 280 470 360 {}
N 660 280 660 360 {}
N 120 280 120 360 {}
N 310 280 310 360 {}
N 560 560 560 640 {}
N 630 530 630 540 {}
N 600 530 630 530 {}
N 40 250 80 250 {}
N 700 250 710 250 {}
N 660 70 660 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 630 540 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 70 530 0 0 {name=n2s_p6 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p9 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p7 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 740 150 0 1 {name=n2s_p8 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 390 210 0 0 {name=n2s_p5 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 180 710 0 0 {name=n2s_p4 lab=IB1 sim_pinnumber=8}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 670 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 80 220 0 0 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 350 220 0 1 {name=Q4 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 430 220 0 0 {name=Q1 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 700 220 0 1 {name=Q2 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 110 360 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 300 360 0 0 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 480 360 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 670 360 0 1 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 180 500 0 0 {name=Q5 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_npn__t1.sym} 600 500 0 1 {name=Q6 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 210 640 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 570 640 0 1 {name=R8 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 660 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 710 250 0 0 {name=n2s_n10 lab=VIN2}
C {n2s_note_net.sym} 156 477 0 0 {name=n2s_t11 txt=net04}
C {n2s_note_net.sym} 596 477 0 0 {name=n2s_t12 txt=net05}
C {n2s_note_net.sym} 565 596 0 0 {name=n2s_t13 txt=net010}
C {n2s_note_net.sym} 315 316 0 0 {name=n2s_t14 txt=net011}
C {n2s_note_net.sym} 125 316 0 0 {name=n2s_t15 txt=net012}
C {n2s_note_net.sym} 665 316 0 0 {name=n2s_t16 txt=net013}
C {n2s_note_net.sym} 475 316 0 0 {name=n2s_t17 txt=net014}
C {n2s_note_net.sym} 225 596 0 0 {name=n2s_t18 txt=net09}
