v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 390 410 390 {}
N 410 390 480 390 {}
N 410 390 410 430 {}
N 410 430 440 430 {}
N 220 430 410 430 {}
N 480 390 480 400 {}
N 480 360 480 390 {}
N 580 250 590 250 {}
N 540 280 540 460 {}
N 420 75 420 140 {}
N 420 330 440 330 {}
N 420 200 420 330 {}
N 540 200 540 220 {}
N 420 200 540 200 {}
N 360 200 420 200 {}
N 360 200 360 220 {}
N 310 75 310 250 {}
N 310 250 320 250 {}
N 360 280 360 300 {}
N 180 380 180 400 {}
N 260 360 260 380 {}
N 100 360 100 380 {}
N 360 360 360 380 {}
N 260 380 360 380 {}
N 180 380 260 380 {}
N 100 380 180 380 {}
N 40 380 100 380 {}
N 40 340 40 380 {}
N 100 260 210 260 {}
N 210 260 210 330 {}
N 210 330 220 330 {}
N 150 280 260 280 {}
N 150 280 150 330 {}
N 140 330 150 330 {}
N 180 75 180 220 {}
N 180 220 190 220 {}
N 170 220 180 220 {}
N 250 220 260 220 {}
N 100 220 110 220 {}
N 260 280 260 300 {}
N 260 220 260 280 {}
N 260 200 260 220 {}
N 100 260 100 300 {}
N 100 220 100 260 {}
N 100 200 100 220 {}
C {n2s_vdd_pin.sym} 100 140 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 460 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 420 75 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 390 390 0 0 {name=n2s_p12 lab=IB1 sim_pinnumber=4}
C {n2s_iopin.sym} 180 75 0 0 {name=n2s_p8 lab=VCONT1 sim_pinnumber=5}
C {n2s_iopin.sym} 590 250 0 1 {name=n2s_p11 lab=VCONT2 sim_pinnumber=6}
C {n2s_iopin.sym} 310 75 0 0 {name=n2s_p9 lab=VCONT3 sim_pinnumber=7}
C {n2s_ind_v__t1.sym} 90 140 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 250 140 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 140 0 0 {name=n2s_r2 lab=VDD}
C {n2s_cap_h__t1.sym} 170 210 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 190 210 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 140 300 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 300 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 400 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 30 280 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 40 280 0 0 {name=n2s_r4 lab=VDD}
C {n2s_nmos3__t1.sym} 320 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v_fv__t1.sym} 350 300 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 410 140 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 440 300 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 480 300 0 0 {name=n2s_r5 lab=VDD}
C {n2s_nmos3__t1.sym} 440 400 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 480 460 0 0 {name=n2s_r6 lab=VSS}
C {n2s_nmos3__t1.sym} 580 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 540 460 0 0 {name=n2s_r7 lab=VSS}
