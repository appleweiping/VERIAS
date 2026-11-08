v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 710 110 710 180 {}
N 440 180 710 180 {}
N 440 150 440 180 {}
N 710 110 720 110 {}
N 440 140 440 150 {}
N 710 10 710 110 {}
N 710 10 990 10 {}
N 990 10 990 110 {}
N 990 110 1200 110 {}
N 230 110 240 110 {}
N 230 110 230 160 {}
N 230 160 280 160 {}
N 280 150 280 160 {}
N 280 140 280 150 {}
N 280 150 440 150 {}
N 440 180 440 220 {}
N 760 160 760 220 {}
N 690 160 760 160 {}
N 690 110 690 160 {}
N 480 110 690 110 {}
N 760 150 760 160 {}
N 1280 110 1360 110 {}
N 1280 110 1280 170 {}
N 970 170 1280 170 {}
N 970 150 970 170 {}
N 920 150 970 150 {}
N 920 140 920 150 {}
N 760 150 920 150 {}
N 760 140 760 150 {}
N 970 110 970 150 {}
N 960 110 970 110 {}
N 120 140 120 340 {}
N 120 340 170 340 {}
N 170 340 170 390 {}
N 160 390 170 390 {}
N 120 340 120 360 {}
N 170 390 560 390 {}
N 800 250 1470 250 {}
N 480 350 600 350 {}
N 600 350 600 360 {}
N 440 350 480 350 {}
N 440 280 440 350 {}
N 480 250 480 350 {}
N 440 250 480 250 {}
N 720 250 760 250 {}
N 720 250 720 340 {}
N 760 280 760 340 {}
N 720 340 760 340 {}
N 600 340 600 350 {}
N 600 340 720 340 {}
N 1290 390 1360 390 {}
N 1240 340 1290 340 {}
N 1290 340 1290 390 {}
N 1240 340 1240 360 {}
N 1280 390 1290 390 {}
N 1240 140 1240 340 {}
N 50 250 400 250 {}
N 1400 350 1420 350 {}
N 1420 350 1420 360 {}
N 1420 360 1470 360 {}
N 1400 350 1400 360 {}
N 1400 140 1400 350 {}
N 1400 420 1400 430 {}
N 1240 420 1240 430 {}
N 600 420 600 430 {}
N 120 420 120 430 {}
N 1400 70 1400 80 {}
N 1240 70 1240 80 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p8 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 1470 360 0 1 {name=p14 lab=Vout sim_pinnumber=2}
C {n2s_ipin.sym} 1470 250 0 1 {name=p13 lab=Vi2 sim_pinnumber=3}
C {n2s_ipin.sym} 50 250 0 0 {name=p12 lab=Vi1 sim_pinnumber=4}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=5}
C {n2s_isrc.sym} 100 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 80 0 1 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 80 0 1 {name=M12 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1200 80 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1360 80 0 0 {name=M11 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 220 0 0 {name=M6 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 800 220 0 1 {name=M5 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 360 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1280 360 0 1 {name=M4 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1360 360 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=r6 lab=VDD}
C {n2s_vdd.sym} 1400 70 0 0 {name=r7 lab=VDD}
C {n2s_gnd_named.sym} 600 430 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 1240 430 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 1400 430 0 0 {name=r11 lab=VSS}
C {n2s_lab.sym} 280 150 0 0 {name=n15 lab=net1}
C {n2s_lab.sym} 760 150 0 0 {name=n16 lab=net3}
C {n2s_lab.sym} 480 350 0 0 {name=n17 lab=net2}
C {n2s_lab.sym} 1240 340 0 0 {name=n18 lab=net4}
C {n2s_lab.sym} 120 340 0 0 {name=n19 lab=net5}
