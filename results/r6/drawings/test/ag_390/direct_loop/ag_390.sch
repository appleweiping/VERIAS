v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 520 280 560 {}
N 360 480 360 520 {}
N 280 520 360 520 {}
N 200 520 280 520 {}
N 200 480 200 520 {}
N 500 280 500 300 {}
N 440 360 440 450 {}
N 440 280 440 300 {}
N 500 280 560 280 {}
N 440 280 500 280 {}
N 360 280 440 280 {}
N 440 450 560 450 {}
N 400 450 440 450 {}
N 70 450 160 450 {}
N 320 450 360 450 {}
N 200 450 240 450 {}
N 360 330 400 330 {}
N 160 330 200 330 {}
N 360 230 380 230 {}
N 180 230 200 230 {}
N 360 130 380 130 {}
N 180 130 200 130 {}
N 70 330 100 330 {}
N 240 330 320 330 {}
N 200 280 280 280 {}
N 280 230 280 280 {}
N 280 230 320 230 {}
N 240 230 280 230 {}
N 200 180 280 180 {}
N 280 130 280 180 {}
N 280 130 320 130 {}
N 240 130 280 130 {}
N 360 360 360 420 {}
N 360 280 360 300 {}
N 360 260 360 280 {}
N 360 160 360 200 {}
N 200 360 200 420 {}
N 200 280 200 300 {}
N 200 260 200 280 {}
N 200 180 200 200 {}
N 200 160 200 180 {}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 160 330 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 70 450 0 0 {name=n2s_p12 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 560 450 0 1 {name=n2s_p14 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 560 280 0 1 {name=n2s_p15 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 70 330 0 0 {name=n2s_p13 lab=VB1 sim_pinnumber=6}
C {n2s_iopin.sym} 280 560 0 0 {name=n2s_p16 lab=IB1 sim_pinnumber=7}
C {n2s_pmos4.sym} 240 100 0 1 {name=M8 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 320 100 0 0 {name=M9 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 240 200 0 1 {name=M6 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 320 200 0 0 {name=M7 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 300 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 300 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 420 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 420 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 300 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 490 300 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 360 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 180 130 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 380 130 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 180 230 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 380 230 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 400 330 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 240 450 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 320 450 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 500 360 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 100 330 0 0 {name=n2s_n17 lab=VB1}
C {n2s_lab.sym} 280 330 0 0 {name=n2s_n18 lab=VB1}
C {n2s_lab.sym} 280 180 0 0 {name=n2s_n19 lab=net019}
C {n2s_lab.sym} 280 280 0 0 {name=n2s_n20 lab=net07}
C {n2s_lab.sym} 200 400 0 0 {name=n2s_n21 lab=net018}
C {n2s_lab.sym} 360 180 0 0 {name=n2s_n22 lab=net016}
C {n2s_lab.sym} 360 400 0 0 {name=n2s_n23 lab=net015}
