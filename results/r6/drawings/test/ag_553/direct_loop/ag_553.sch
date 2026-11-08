v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -10 460 20 460 {}
N 130 100 160 100 {}
N 560 360 560 380 {}
N 560 280 560 300 {}
N 500 280 500 300 {}
N 560 280 620 280 {}
N 500 280 560 280 {}
N 400 280 500 280 {}
N 340 430 360 430 {}
N 340 430 340 510 {}
N 110 510 340 510 {}
N 110 430 110 510 {}
N 110 380 110 430 {}
N 40 380 40 400 {}
N 40 380 110 380 {}
N -10 380 40 380 {}
N 110 430 140 430 {}
N 80 430 110 430 {}
N 20 460 40 460 {}
N 20 430 20 460 {}
N 20 430 40 430 {}
N 180 460 200 460 {}
N 200 430 200 460 {}
N 180 430 200 430 {}
N 400 460 420 460 {}
N 420 430 420 460 {}
N 400 430 420 430 {}
N 400 360 400 400 {}
N 420 330 420 350 {}
N 400 330 420 330 {}
N 310 330 360 330 {}
N 400 280 400 300 {}
N 400 260 400 280 {}
N 310 230 360 230 {}
N 420 210 420 230 {}
N 400 230 420 230 {}
N 400 160 400 200 {}
N 400 100 420 100 {}
N 420 100 420 130 {}
N 400 130 420 130 {}
N 180 190 180 400 {}
N 180 160 180 190 {}
N 180 190 240 190 {}
N 240 130 240 190 {}
N 240 130 360 130 {}
N 220 130 240 130 {}
N 160 100 180 100 {}
N 160 100 160 130 {}
N 160 130 180 130 {}
C {n2s_vdd_pin.sym} 180 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 40 460 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} -10 380 0 0 {name=n2s_p12 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 310 230 0 0 {name=n2s_p13 lab=VCONT1 sim_pinnumber=4}
C {n2s_iopin.sym} 310 330 0 0 {name=n2s_p14 lab=VCONT2 sim_pinnumber=5}
C {n2s_iopin.sym} 620 280 0 1 {name=n2s_p15 lab=VCONT3 sim_pinnumber=6}
C {n2s_pmos4.sym} 220 100 0 1 {name=M4 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 140 400 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 400 0 1 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 100 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 200 0 0 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 360 300 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 360 400 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 490 300 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 550 300 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 550 380 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 210 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 180 460 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 400 460 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 420 350 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 500 360 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 560 440 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 130 100 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} -10 460 0 0 {name=n2s_n11 lab=VSS}
