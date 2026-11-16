v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 420 280 430 {}
N 280 430 440 430 {}
N 440 430 600 430 {}
N 600 420 600 430 {}
N 760 420 760 430 {}
N 600 430 760 430 {}
N 860 70 940 70 {}
N 860 70 860 80 {}
N 820 70 860 70 {}
N 820 70 820 430 {}
N 760 430 820 430 {}
N 440 420 440 430 {}
N 280 70 280 80 {}
N 600 70 600 80 {}
N 120 70 280 70 {}
N 80 70 120 70 {}
N 120 70 120 80 {}
N 440 70 440 80 {}
N 280 70 440 70 {}
N 440 70 600 70 {}
N 600 70 760 70 {}
N 760 70 760 80 {}
N 860 140 860 150 {}
N 860 150 940 150 {}
N 860 150 860 360 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 120 150 120 360 {}
N 710 250 720 250 {}
N 710 190 710 250 {}
N 680 190 710 190 {}
N 550 250 560 250 {}
N 550 190 550 250 {}
N 520 190 550 190 {}
N 360 190 390 190 {}
N 390 190 390 250 {}
N 390 250 400 250 {}
N 760 140 760 220 {}
N 760 280 760 360 {}
N 600 280 600 360 {}
N 600 140 600 220 {}
N 440 280 440 360 {}
N 440 140 440 220 {}
N 280 280 280 360 {}
N 280 140 280 220 {}
N 900 110 940 110 {}
N 40 110 80 110 {}
N 780 230 780 250 {}
N 760 250 780 250 {}
N 620 230 620 250 {}
N 600 250 620 250 {}
N 460 230 460 250 {}
N 440 250 460 250 {}
N 300 230 300 250 {}
N 280 250 300 250 {}
N 200 250 240 250 {}
N 860 420 860 430 {}
N 120 420 120 430 {}
C {n2s_vdd_pin.sym} 300 230 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p13 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 940 110 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 940 150 0 1 {name=n2s_p16 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 80 70 0 0 {name=n2s_p7 lab=IB1 sim_pinnumber=7}
C {n2s_ipin.sym} 940 70 0 1 {name=n2s_p8 lab=IB2 sim_pinnumber=8}
C {n2s_ipin.sym} 200 250 0 0 {name=n2s_p9 lab=VCONT1 sim_pinnumber=9}
C {n2s_ipin.sym} 360 190 0 0 {name=n2s_p10 lab=VCONT2 sim_pinnumber=10}
C {n2s_ipin.sym} 520 190 0 0 {name=n2s_p11 lab=VCONT3 sim_pinnumber=11}
C {n2s_ipin.sym} 680 190 0 0 {name=n2s_p12 lab=VCONT4 sim_pinnumber=12}
C {n2s_pmos_bs3__t1.sym} 80 80 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_res_v__t1.sym} 270 80 0 0 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 430 80 0 0 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 590 80 0 0 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 750 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_pmos_bs3__t1.sym} 900 80 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos4__t1.sym} 240 220 0 0 {name=M5 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_pmos4__t1.sym} 400 220 0 0 {name=M4 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_pmos4__t1.sym} 560 220 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_pmos4__t1.sym} 720 220 0 0 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_res_v__t1.sym} 110 360 0 0 {name=R9 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 270 360 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 430 360 0 0 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 590 360 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 750 360 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 870 360 0 1 {name=R8 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 460 230 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 620 230 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 780 230 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 860 430 0 0 {name=n2s_r6 lab=VSS}
C {n2s_note_net.sym} 247 176 0 0 {name=n2s_t17 txt=net23}
C {n2s_note_net.sym} 285 316 0 0 {name=n2s_t18 txt=net24}
C {n2s_note_net.sym} 407 176 0 0 {name=n2s_t19 txt=net25}
C {n2s_note_net.sym} 445 316 0 0 {name=n2s_t20 txt=net26}
C {n2s_note_net.sym} 567 176 0 0 {name=n2s_t21 txt=net27}
C {n2s_note_net.sym} 605 316 0 0 {name=n2s_t22 txt=net28}
C {n2s_note_net.sym} 765 316 0 0 {name=n2s_t23 txt=net29}
C {n2s_note_net.sym} 765 176 0 0 {name=n2s_t24 txt=net30}
