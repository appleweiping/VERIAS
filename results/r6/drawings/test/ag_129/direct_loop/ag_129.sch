v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 410 520 420 520 {}
N 350 20 420 20 {}
N 40 450 60 450 {}
N 40 400 40 450 {}
N 100 400 100 420 {}
N 40 400 100 400 {}
N 10 400 40 400 {}
N 100 400 220 400 {}
N 220 330 220 340 {}
N 220 330 300 330 {}
N 200 330 220 330 {}
N 10 330 140 330 {}
N 200 130 300 130 {}
N 200 130 200 150 {}
N 200 100 200 130 {}
N 200 230 340 230 {}
N 200 210 200 230 {}
N 340 230 420 230 {}
N 340 230 340 300 {}
N 340 160 340 230 {}
N 100 480 120 480 {}
N 120 450 120 480 {}
N 100 450 120 450 {}
N 340 360 360 360 {}
N 360 330 360 360 {}
N 340 330 360 330 {}
N 340 100 360 100 {}
N 360 100 360 130 {}
N 340 130 360 130 {}
C {n2s_vdd_pin.sym} 340 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 340 360 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 10 330 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 420 230 0 1 {name=n2s_p7 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 10 400 0 0 {name=n2s_p6 lab=IB1 sim_pinnumber=5}
C {n2s_pmos4.sym} 300 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 300 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 60 420 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 190 40 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 190 150 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 200 320 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 210 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 200 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 100 480 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 420 20 0 1 {name=n2s_n8 lab=VDD}
C {n2s_lab.sym} 420 520 0 1 {name=n2s_n9 lab=VSS}
C {n2s_vdd.sym} 350 20 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd_named.sym} 410 520 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab.sym} 260 130 0 0 {name=n2s_n12 lab=net02}
C {n2s_lab.sym} 260 330 0 0 {name=n2s_n13 lab=net30}
