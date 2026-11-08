v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 530 570 530 {}
N 570 110 570 530 {}
N 480 110 570 110 {}
N 480 80 480 110 {}
N 380 80 480 80 {}
N 380 80 380 110 {}
N 150 110 380 110 {}
N 470 110 480 110 {}
N 280 490 280 500 {}
N 120 490 280 490 {}
N 120 420 120 490 {}
N 280 490 440 490 {}
N 440 420 440 490 {}
N 440 280 440 290 {}
N 400 110 410 110 {}
N 400 110 400 150 {}
N 400 150 470 150 {}
N 470 150 470 290 {}
N 440 290 470 290 {}
N 440 290 440 360 {}
N 120 280 120 290 {}
N 80 110 90 110 {}
N 80 110 80 290 {}
N 80 290 120 290 {}
N 120 290 120 360 {}
N 160 250 370 250 {}
N 370 250 400 250 {}
N 370 230 370 250 {}
N 360 230 370 230 {}
N 480 390 520 390 {}
N 40 390 80 390 {}
N 280 560 280 570 {}
N 440 210 440 220 {}
N 120 210 120 220 {}
C {n2s_vdd_pin.sym} 120 210 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 570 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 390 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 390 0 1 {name=p6 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 360 230 0 0 {name=p4 lab=VB1 sim_pinnumber=5}
C {n2s_cap_h.sym} 90 100 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 470 100 0 1 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 160 220 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 220 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 210 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 120 290 0 0 {name=n7 lab=VOUT1}
C {n2s_lab.sym} 440 290 0 0 {name=n8 lab=VOUT2}
C {n2s_lab.sym} 280 490 0 0 {name=n9 lab=net012}
C {n2s_lab.sym} 480 110 0 0 {name=n10 lab=net013}
