v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 180 430 180 {}
N 430 110 430 180 {}
N 430 110 450 110 {}
N 340 150 390 150 {}
N 340 110 340 150 {}
N 340 110 350 110 {}
N 330 110 340 110 {}
N 390 180 390 500 {}
N 390 150 390 180 {}
N 390 140 390 150 {}
N 290 320 290 530 {}
N 290 530 290 640 {}
N 290 530 350 530 {}
N 390 600 430 600 {}
N 430 600 430 670 {}
N 430 670 450 670 {}
N 390 560 390 600 {}
N 330 670 360 670 {}
N 360 630 360 670 {}
N 360 630 390 630 {}
N 390 630 390 640 {}
N 390 600 390 630 {}
N 120 140 120 250 {}
N 120 250 180 250 {}
N 120 250 120 260 {}
N 240 250 290 250 {}
N 290 250 290 260 {}
N 290 140 290 250 {}
N 120 560 120 640 {}
N 120 420 120 500 {}
N 490 140 490 150 {}
N 490 150 560 150 {}
N 490 630 560 630 {}
N 490 630 490 640 {}
N 120 320 120 360 {}
N 490 700 490 710 {}
N 390 700 390 710 {}
N 290 700 290 710 {}
N 120 700 120 710 {}
N 490 70 490 80 {}
N 390 70 390 80 {}
N 290 70 290 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 710 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 560 630 0 1 {name=n2s_p9 lab=IB1 sim_pinnumber=3}
C {n2s_opin.sym} 560 150 0 1 {name=n2s_p10 lab=IB2 sim_pinnumber=4}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 330 80 0 1 {name=Q1 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 350 80 0 0 {name=Q0 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_pnp__t1.sym} 450 80 0 0 {name=Q2 n2s_sub=0 model=pnp format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_diode_v__t1.sym} 110 260 0 0 {name=D0 model=diode format="@name @@a @@k @model"}
C {n2s_diode_h__t1.sym} 180 240 0 0 {name=D4 model=diode format="@name @@a @@k @model"}
C {n2s_res_v__t1.sym} 280 260 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_diode_v__t1.sym} 110 360 0 0 {name=D1 model=diode format="@name @@a @@k @model"}
C {n2s_diode_v__t1.sym} 110 500 0 0 {name=D2 model=diode format="@name @@a @@k @model"}
C {n2s_npn__t1.sym} 350 500 0 0 {name=Q3 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_diode_v__t1.sym} 110 640 0 0 {name=D3 model=diode format="@name @@a @@k @model"}
C {n2s_npn__t1.sym} 330 640 0 1 {name=Q5 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_res_v__t1.sym} 380 640 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 450 640 0 0 {name=Q4 n2s_sub=0 model=npn format="@name @@c @@b @@e @n2s_sub @model"}
C {n2s_vdd.sym} 290 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 390 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 490 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 290 710 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 390 710 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 490 710 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 390 250 0 0 {name=n2s_n11 lab=net05}
C {n2s_lab.sym} 390 600 0 0 {name=n2s_n12 lab=net07}
C {n2s_lab.sym} 120 250 0 0 {name=n2s_n13 lab=net01}
C {n2s_lab.sym} 290 250 0 0 {name=n2s_n14 lab=net02}
C {n2s_lab.sym} 290 530 0 0 {name=n2s_n15 lab=net03}
C {n2s_note_net.sym} 125 456 0 0 {name=n2s_t16 txt=net015}
C {n2s_note_net.sym} 125 596 0 0 {name=n2s_t17 txt=net016}
C {n2s_note_net.sym} 125 336 0 0 {name=n2s_t18 txt=net014}
