v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 360 210 380 210 {}
N 140 210 160 210 {}
N 480 210 520 210 {}
N 480 270 480 300 {}
N 480 210 480 270 {}
N 480 120 480 210 {}
N 380 330 440 330 {}
N 380 270 380 330 {}
N 380 270 420 270 {}
N 320 270 380 270 {}
N 320 270 320 300 {}
N 320 240 320 270 {}
N 260 330 280 330 {}
N 240 330 260 330 {}
N 260 270 260 330 {}
N 200 270 260 270 {}
N 200 270 200 300 {}
N 200 240 200 270 {}
N 320 160 320 180 {}
N 260 160 320 160 {}
N 200 160 260 160 {}
N 200 160 200 180 {}
N 260 120 260 160 {}
N 80 330 100 330 {}
N 100 270 100 330 {}
N 40 270 100 270 {}
N 40 270 40 300 {}
N 40 240 40 270 {}
N 420 90 440 90 {}
N 420 90 420 130 {}
N 100 130 420 130 {}
N 40 130 100 130 {}
N 40 130 40 180 {}
N 40 120 40 130 {}
N 100 90 100 130 {}
N 100 90 220 90 {}
N 80 90 100 90 {}
C {n2s_iopin.sym} 380 210 0 1 {name=n2s_p9 lab=INP sim_pinnumber=1}
C {n2s_iopin.sym} 520 210 0 1 {name=n2s_p10 lab=OUT sim_pinnumber=2}
C {n2s_vdd_pin.sym} 40 60 0 0 {name=n2s_p1 lab=VCC sim_pinnumber=3}
C {n2s_iopin.sym} 140 210 0 0 {name=n2s_p8 lab=INN sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 80 60 0 1 {name=M5 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 30 180 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 300 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 60 0 0 {name=M4 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 160 180 0 0 {name=M6 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 360 180 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 240 300 0 1 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 300 0 0 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 440 60 0 0 {name=M3 body=VCC model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 440 300 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 420 260 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 60 0 0 {name=n2s_r2 lab=VCC}
C {n2s_vdd.sym} 480 60 0 0 {name=n2s_r3 lab=VCC}
C {n2s_gnd.sym} 40 360 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 200 360 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 320 360 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 480 360 0 0 {name=n2s_r7 lab=0}
