v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 350 {}
N 70 350 120 350 {}
N 70 350 70 390 {}
N 70 390 80 390 {}
N 320 390 330 390 {}
N 330 390 400 390 {}
N 70 390 70 480 {}
N 70 480 330 480 {}
N 330 390 330 480 {}
N 120 350 120 360 {}
N 600 350 600 360 {}
N 600 140 600 150 {}
N 600 150 610 150 {}
N 610 140 610 150 {}
N 610 140 640 140 {}
N 600 150 600 210 {}
N 560 250 570 250 {}
N 560 210 560 250 {}
N 560 210 600 210 {}
N 600 300 600 350 {}
N 600 300 660 300 {}
N 660 210 660 300 {}
N 600 210 660 210 {}
N 440 350 600 350 {}
N 440 350 440 360 {}
N 230 300 280 300 {}
N 230 250 230 300 {}
N 160 110 220 110 {}
N 220 110 220 250 {}
N 220 250 230 250 {}
N 280 280 280 300 {}
N 230 250 240 250 {}
N 280 300 280 360 {}
N 440 140 440 150 {}
N 490 110 560 110 {}
N 490 110 490 150 {}
N 440 150 490 150 {}
N 400 250 410 250 {}
N 400 150 440 150 {}
N 400 150 400 250 {}
N 370 250 400 250 {}
N 630 250 640 250 {}
N 640 250 640 280 {}
N 480 280 640 280 {}
N 480 250 480 280 {}
N 470 250 480 250 {}
N 280 140 280 220 {}
N 600 420 600 430 {}
N 440 420 440 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 370 250 0 0 {name=p9 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 640 140 0 1 {name=p10 lab=VOUT sim_pinnumber=4}
C {n2s_pmos3.sym} 160 80 0 1 {name=MB3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 80 0 0 {name=RS model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 80 0 0 {name=CE model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 220 0 0 {name=MB4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 470 240 0 1 {name=RZ model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 570 240 0 0 {name=CC model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=MB1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 360 0 1 {name=MB2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M11 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 360 0 0 {name=CL model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 280 430 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 440 430 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 600 430 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 70 390 0 0 {name=n11 lab=net02}
C {n2s_lab.sym} 230 250 0 0 {name=n12 lab=net05}
C {n2s_note_net.sym} 543 267 0 0 {name=t13 txt=net011}
C {n2s_note_net.sym} 285 176 0 0 {name=t14 txt=net013}
