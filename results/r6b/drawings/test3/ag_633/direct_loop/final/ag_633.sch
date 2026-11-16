v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 160 720 160 {}
N 700 160 700 240 {}
N 700 80 700 160 {}
N 640 270 660 270 {}
N 640 160 640 270 {}
N 640 50 640 160 {}
N 640 50 660 50 {}
N 600 160 640 160 {}
N 600 160 600 240 {}
N 600 80 600 160 {}
N 480 230 500 230 {}
N 360 170 500 170 {}
N 500 80 500 170 {}
N 540 270 560 270 {}
N 40 230 40 240 {}
N 100 230 100 270 {}
N 40 230 100 230 {}
N 10 230 40 230 {}
N 100 270 220 270 {}
N 80 270 100 270 {}
N 260 220 260 240 {}
N 320 200 320 220 {}
N 260 220 320 220 {}
N 200 220 260 220 {}
N 200 200 200 220 {}
N 10 170 160 170 {}
N 440 50 440 120 {}
N 440 50 460 50 {}
N 420 50 440 50 {}
N 380 80 380 120 {}
N 540 50 560 50 {}
N 540 50 540 120 {}
N 440 120 540 120 {}
N 380 120 440 120 {}
N 320 120 380 120 {}
N 320 120 320 140 {}
N 320 90 320 120 {}
N 320 80 320 90 {}
N 250 90 320 90 {}
N 250 50 250 90 {}
N 240 50 250 50 {}
N 200 120 200 140 {}
N 200 80 200 120 {}
N 140 80 140 120 {}
N 270 50 280 50 {}
N 270 50 270 120 {}
N 200 120 270 120 {}
N 140 120 200 120 {}
N 90 120 140 120 {}
N 90 50 90 120 {}
N 90 50 100 50 {}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 40 300 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 10 170 0 0 {name=n2s_p12 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 720 160 0 1 {name=n2s_p15 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 480 230 0 0 {name=n2s_p14 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 10 230 0 0 {name=n2s_p13 lab=IB1 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 100 20 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 20 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 280 20 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 420 20 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 460 20 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 20 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 660 20 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 140 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 140 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 490 170 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 240 0 1 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 240 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 240 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 660 240 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 200 20 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 320 20 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 380 20 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 500 20 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 600 20 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 700 20 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 260 300 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 600 300 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 700 300 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 540 270 0 0 {name=n2s_n16 lab=IB1}
