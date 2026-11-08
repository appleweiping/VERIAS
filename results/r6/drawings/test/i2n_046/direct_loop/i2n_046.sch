v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 580 270 600 270 {}
N 600 130 600 270 {}
N 580 130 600 130 {}
N 200 270 220 270 {}
N 200 130 200 270 {}
N 200 130 220 130 {}
N 90 490 360 490 {}
N 500 370 700 370 {}
N 90 370 300 370 {}
N 400 430 400 460 {}
N 460 400 460 430 {}
N 400 430 460 430 {}
N 340 430 400 430 {}
N 340 400 340 430 {}
N 420 400 460 400 {}
N 420 370 420 400 {}
N 420 370 460 370 {}
N 340 400 380 400 {}
N 380 370 380 400 {}
N 340 370 380 370 {}
N 460 310 500 310 {}
N 500 310 540 310 {}
N 540 300 540 310 {}
N 300 310 340 310 {}
N 260 310 300 310 {}
N 260 300 260 310 {}
N 460 310 460 340 {}
N 460 280 460 310 {}
N 340 310 340 340 {}
N 340 280 340 310 {}
N 500 250 500 310 {}
N 460 250 500 250 {}
N 260 270 300 270 {}
N 300 270 300 310 {}
N 300 250 300 270 {}
N 300 250 340 250 {}
N 540 160 540 200 {}
N 460 200 540 200 {}
N 390 200 460 200 {}
N 340 180 410 180 {}
N 260 180 340 180 {}
N 260 160 260 180 {}
N 410 250 420 250 {}
N 410 180 410 250 {}
N 410 130 410 180 {}
N 410 130 420 130 {}
N 380 250 390 250 {}
N 390 200 390 250 {}
N 390 130 390 200 {}
N 380 130 390 130 {}
N 460 200 460 220 {}
N 460 160 460 200 {}
N 340 180 340 220 {}
N 340 160 340 180 {}
N 50 60 130 60 {}
C {n2s_vdd_pin.sym} 260 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 90 370 0 0 {name=n2s_p10 lab=V1P sim_pinnumber=2}
C {n2s_iopin.sym} 90 490 0 0 {name=n2s_p11 lab=latch sim_pinnumber=3}
C {n2s_iopin.sym} 700 370 0 1 {name=n2s_p12 lab=VIN sim_pinnumber=4}
C {n2s_pmos3.sym} 380 100 0 1 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 420 100 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 380 220 0 1 {name=M10 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 420 220 0 0 {name=M11 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 340 0 0 {name=M7 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 500 340 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 460 0 0 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 220 100 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4_fv.sym} 220 240 0 0 {name=M4 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 580 100 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 580 240 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 340 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 460 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 540 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 260 240 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 540 240 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 130 60 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd.sym} 400 520 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 50 60 0 0 {name=n2s_n9 lab=VDD}
C {n2s_lab.sym} 200 200 0 0 {name=n2s_n13 lab=net1}
C {n2s_lab.sym} 600 200 0 0 {name=n2s_n14 lab=net2}
C {n2s_lab.sym} 300 180 0 0 {name=n2s_n15 lab=net3}
C {n2s_lab.sym} 500 200 0 0 {name=n2s_n16 lab=net4}
C {n2s_lab.sym} 300 310 0 0 {name=n2s_n17 lab=net8}
C {n2s_lab.sym} 500 310 0 0 {name=n2s_n18 lab=net6}
C {n2s_lab.sym} 370 430 0 0 {name=n2s_n19 lab=net7}
