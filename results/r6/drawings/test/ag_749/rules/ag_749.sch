v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 290 440 290 {}
N 440 280 440 290 {}
N 390 290 390 390 {}
N 390 390 400 390 {}
N 380 290 390 290 {}
N 280 280 280 290 {}
N 280 290 380 290 {}
N 380 110 400 110 {}
N 380 110 380 290 {}
N 440 140 440 210 {}
N 600 350 600 360 {}
N 440 210 440 220 {}
N 600 350 620 350 {}
N 620 350 620 360 {}
N 620 360 640 360 {}
N 440 350 600 350 {}
N 410 210 440 210 {}
N 410 210 410 310 {}
N 410 310 440 310 {}
N 440 310 440 350 {}
N 440 350 440 360 {}
N 280 210 280 220 {}
N 150 210 280 210 {}
N 120 210 120 220 {}
N 120 210 150 210 {}
N 120 310 120 360 {}
N 120 310 150 310 {}
N 150 210 150 310 {}
N 120 280 120 300 {}
N 80 300 120 300 {}
N 480 250 520 250 {}
N 40 250 80 250 {}
N 40 390 80 390 {}
N 600 420 600 430 {}
N 440 420 440 430 {}
N 120 420 120 430 {}
N 440 70 440 80 {}
C {n2s_vdd_pin.sym} 440 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 80 300 0 0 {name=p8 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 640 360 0 1 {name=p9 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 40 390 0 0 {name=p5 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 40 250 0 0 {name=p6 lab=VCONT2 sim_pinnumber=6}
C {n2s_iopin.sym} 520 250 0 1 {name=p7 lab=VCONT3 sim_pinnumber=7}
C {n2s_pmos3.sym} 400 80 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v_fv.sym} 270 220 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 590 360 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 440 430 0 0 {name=r3 lab=VSS}
C {n2s_gnd_named.sym} 600 430 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 380 290 0 0 {name=n10 lab=net4}
C {n2s_lab.sym} 150 210 0 0 {name=n11 lab=net3}
