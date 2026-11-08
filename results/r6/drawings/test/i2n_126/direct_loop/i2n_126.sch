v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 590 500 840 500 {}
N 590 270 590 500 {}
N 560 270 590 270 {}
N -30 500 290 500 {}
N 290 270 290 500 {}
N 290 270 320 270 {}
N 720 200 840 200 {}
N 720 200 720 240 {}
N 720 160 720 200 {}
N 500 270 500 340 {}
N 500 270 520 270 {}
N 380 270 380 340 {}
N 360 270 380 270 {}
N 440 340 440 380 {}
N 520 300 520 340 {}
N 500 340 520 340 {}
N 440 340 500 340 {}
N 380 340 440 340 {}
N 360 340 380 340 {}
N 360 300 360 340 {}
N 360 210 460 210 {}
N 460 130 460 210 {}
N 460 130 480 130 {}
N 420 220 520 220 {}
N 420 130 420 220 {}
N 400 130 420 130 {}
N 520 220 520 240 {}
N 520 180 520 220 {}
N 520 160 520 180 {}
N 600 160 600 180 {}
N 520 180 600 180 {}
N 600 180 660 180 {}
N 660 130 660 180 {}
N 660 130 680 130 {}
N 640 130 660 130 {}
N 360 210 360 240 {}
N 360 180 360 210 {}
N 360 160 360 180 {}
N 280 160 280 180 {}
N 280 180 360 180 {}
N 220 180 280 180 {}
N 220 130 220 180 {}
N 220 130 240 130 {}
N 200 130 220 130 {}
N 760 270 780 270 {}
N 780 20 780 270 {}
N 100 20 780 20 {}
N 100 20 100 200 {}
N 100 270 120 270 {}
N 100 200 100 270 {}
N 100 200 160 200 {}
N 160 200 160 240 {}
N 160 160 160 200 {}
N 70 410 400 410 {}
N 60 410 70 410 {}
N 70 340 70 410 {}
N 20 340 70 340 {}
N 20 340 20 380 {}
N 20 160 20 340 {}
N -30 460 20 460 {}
N 20 440 20 460 {}
N 440 440 440 460 {}
N 720 300 720 320 {}
N 160 300 160 320 {}
N -30 80 20 80 {}
N 720 80 720 100 {}
N 600 80 600 100 {}
N 520 80 520 100 {}
N 360 80 360 100 {}
N 280 80 280 100 {}
N 160 80 160 100 {}
N 20 80 20 100 {}
C {n2s_gnd_named_pin.sym} 160 320 0 0 {name=n2s_p8 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 840 200 0 1 {name=n2s_p16 lab=Vout sim_pinnumber=2}
C {n2s_iopin.sym} 840 500 0 1 {name=n2s_p15 lab=Vi2 sim_pinnumber=3}
C {n2s_iopin.sym} -30 500 0 0 {name=n2s_p14 lab=Vi1 sim_pinnumber=4}
C {n2s_vdd_pin.sym} 20 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=5}
C {n2s_isrc.sym} 0 100 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 60 380 0 1 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 100 0 1 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 120 240 0 0 {name=M4 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 100 0 0 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 100 0 1 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 240 0 0 {name=M6 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 380 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 100 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 100 0 1 {name=M12 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 240 0 1 {name=M5 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 100 0 0 {name=M11 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 240 0 1 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 160 80 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 280 80 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 360 80 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 520 80 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 600 80 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 720 80 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 720 320 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 440 460 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 20 460 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} -30 80 0 0 {name=n2s_n12 lab=VDD}
C {n2s_lab.sym} -30 460 0 0 {name=n2s_n13 lab=VSS}
