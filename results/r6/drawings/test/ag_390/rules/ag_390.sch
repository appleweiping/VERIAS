v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 600 240 670 {}
N 240 600 370 600 {}
N 370 350 370 600 {}
N 280 350 370 350 {}
N 290 280 320 280 {}
N 290 280 290 290 {}
N 280 290 290 290 {}
N 280 290 280 350 {}
N 280 280 280 290 {}
N 240 670 250 670 {}
N 280 350 280 360 {}
N 240 670 240 700 {}
N 240 700 280 700 {}
N 280 700 280 780 {}
N 120 300 170 300 {}
N 170 250 170 300 {}
N 120 280 120 300 {}
N 170 250 240 250 {}
N 160 250 170 250 {}
N 120 300 120 360 {}
N 160 110 170 110 {}
N 170 110 240 110 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 140 120 160 {}
N 120 160 120 220 {}
N 210 390 240 390 {}
N 200 350 210 350 {}
N 210 350 210 390 {}
N 160 390 210 390 {}
N 120 420 120 500 {}
N 280 140 280 220 {}
N 280 420 280 500 {}
N 120 560 120 580 {}
N 80 580 120 580 {}
N 310 670 350 670 {}
N 40 530 80 530 {}
N 280 840 280 850 {}
N 320 530 330 530 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 280 560 280 570 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 850 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 530 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 350 670 0 1 {name=p9 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 320 280 0 1 {name=p6 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 200 350 0 0 {name=p4 lab=VB1 sim_pinnumber=6}
C {n2s_iopin.sym} 80 580 0 0 {name=p7 lab=IB1 sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 220 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 220 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 500 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 250 660 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 780 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 280 570 0 0 {name=n8 lab=IB1}
C {n2s_lab.sym} 330 530 0 0 {name=n10 lab=VIN2}
C {n2s_lab.sym} 120 160 0 0 {name=n11 lab=net019}
C {n2s_lab.sym} 120 300 0 0 {name=n12 lab=net07}
C {n2s_note_net.sym} 285 456 0 0 {name=t13 txt=net015}
C {n2s_note_net.sym} 285 176 0 0 {name=t14 txt=net016}
C {n2s_note_net.sym} 125 456 0 0 {name=t15 txt=net018}
