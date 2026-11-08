v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 350 760 350 {}
N 760 350 760 360 {}
N 440 350 600 350 {}
N 440 280 440 350 {}
N 760 350 790 350 {}
N 790 350 790 360 {}
N 790 360 840 360 {}
N 600 350 600 500 {}
N 440 350 440 360 {}
N 120 300 170 300 {}
N 170 250 170 300 {}
N 120 280 120 300 {}
N 160 250 170 250 {}
N 170 250 400 250 {}
N 120 300 120 360 {}
N 160 110 170 110 {}
N 170 110 400 110 {}
N 120 140 120 160 {}
N 170 110 170 160 {}
N 120 160 170 160 {}
N 120 160 120 220 {}
N 480 530 570 530 {}
N 570 530 570 570 {}
N 570 570 600 570 {}
N 630 560 840 560 {}
N 630 560 630 570 {}
N 600 570 630 570 {}
N 600 560 600 570 {}
N 440 560 440 570 {}
N 120 570 440 570 {}
N 120 560 120 570 {}
N 120 570 120 580 {}
N 80 580 120 580 {}
N 360 370 370 370 {}
N 370 370 370 390 {}
N 370 390 400 390 {}
N 160 390 370 390 {}
N 120 420 120 500 {}
N 440 140 440 220 {}
N 440 420 440 500 {}
N 40 530 80 530 {}
N 760 420 760 430 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 760 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 530 0 0 {name=p6 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 560 0 1 {name=p7 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 840 360 0 1 {name=p8 lab=VOUT1 sim_pinnumber=5}
C {n2s_ipin.sym} 360 370 0 0 {name=p5 lab=VB1 sim_pinnumber=6}
C {n2s_ipin.sym} 80 580 0 0 {name=p4 lab=IB1 sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 220 0 1 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 220 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 750 360 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 500 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 500 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 500 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 120 160 0 0 {name=n9 lab=net019}
C {n2s_lab.sym} 120 300 0 0 {name=n10 lab=net07}
C {n2s_note_net.sym} 445 456 0 0 {name=t11 txt=net015}
C {n2s_note_net.sym} 445 176 0 0 {name=t12 txt=net016}
C {n2s_note_net.sym} 125 456 0 0 {name=t13 txt=net018}
