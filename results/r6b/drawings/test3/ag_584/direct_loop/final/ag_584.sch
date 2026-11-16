v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 480 140 480 {}
N 800 440 800 480 {}
N 140 480 800 480 {}
N 140 440 140 480 {}
N 470 430 470 450 {}
N 520 410 520 430 {}
N 470 430 520 430 {}
N 420 430 470 430 {}
N 420 410 420 430 {}
N 560 380 800 380 {}
N 800 330 800 380 {}
N 140 380 380 380 {}
N 140 330 140 380 {}
N 520 280 520 350 {}
N 420 310 420 350 {}
N 700 260 700 310 {}
N 420 310 700 310 {}
N 240 310 420 310 {}
N 240 260 240 310 {}
N 620 260 620 280 {}
N 520 280 620 280 {}
N 320 280 520 280 {}
N 320 260 320 280 {}
N 510 230 580 230 {}
N 360 230 390 230 {}
N 840 410 870 410 {}
N 870 230 870 410 {}
N 740 230 870 230 {}
N 870 230 900 230 {}
N 70 410 100 410 {}
N 70 230 70 410 {}
N 70 230 200 230 {}
N 40 230 70 230 {}
N 700 120 700 200 {}
N 620 120 620 200 {}
N 620 120 700 120 {}
N 700 120 760 120 {}
N 760 120 900 120 {}
N 240 120 240 200 {}
N 320 120 320 200 {}
N 240 120 320 120 {}
N 180 120 240 120 {}
N 40 120 180 120 {}
C {n2s_vdd_pin.sym} 180 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 180 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 230 0 0 {name=n2s_p9 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 900 230 0 1 {name=n2s_p10 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p7 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 900 120 0 1 {name=n2s_p8 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 470 450 0 0 {name=n2s_p11 lab=IB1 sim_pinnumber=7}
C {n2s_iopin.sym} 40 480 0 0 {name=n2s_p12 lab=IB2 sim_pinnumber=8}
C {n2s_ind_v__t1.sym} 170 60 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v_fv__t1.sym} 170 120 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 750 60 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 760 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_cap_v__t1.sym} 750 120 0 0 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 760 180 0 0 {name=n2s_r4 lab=VSS}
C {n2s_nmos3__t1.sym} 200 200 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 200 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 200 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 740 200 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 380 350 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 350 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 140 270 0 0 {name=n2s_r5 lab=VDD}
C {n2s_res_v__t1.sym} 130 270 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 100 380 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 800 270 0 0 {name=n2s_r6 lab=VDD}
C {n2s_res_v__t1.sym} 790 270 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 840 380 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_lab.sym} 390 230 0 0 {name=n2s_n13 lab=VIN2}
C {n2s_lab.sym} 510 230 0 0 {name=n2s_n14 lab=VIN1}
