v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 460 440 500 {}
N 760 420 760 450 {}
N 440 450 760 450 {}
N 440 450 440 460 {}
N 120 420 120 460 {}
N 120 460 440 460 {}
N 310 250 320 250 {}
N 320 250 320 280 {}
N 320 280 380 280 {}
N 380 530 400 530 {}
N 380 280 380 530 {}
N 380 280 640 280 {}
N 640 250 640 280 {}
N 630 250 640 250 {}
N 160 110 690 110 {}
N 690 110 720 110 {}
N 680 90 690 90 {}
N 690 90 690 110 {}
N 560 250 570 250 {}
N 560 210 560 250 {}
N 560 210 760 210 {}
N 760 210 760 360 {}
N 760 140 760 210 {}
N 120 140 120 250 {}
N 120 250 250 250 {}
N 120 250 120 360 {}
N 800 390 840 390 {}
N 40 390 80 390 {}
N 440 560 440 570 {}
N 760 70 760 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 440 570 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 390 0 1 {name=p6 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 680 90 0 0 {name=p4 lab=VB1 sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 250 240 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 630 240 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 800 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 760 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 120 250 0 0 {name=n7 lab=VOUT1}
C {n2s_lab.sym} 760 210 0 0 {name=n8 lab=VOUT2}
C {n2s_lab.sym} 440 460 0 0 {name=n9 lab=net012}
C {n2s_lab.sym} 380 280 0 0 {name=n10 lab=net013}
