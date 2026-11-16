v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 480 300 480 360 {}
N 380 300 380 360 {}
N 440 160 440 300 {}
N 480 300 520 300 {}
N 440 300 480 300 {}
N 380 300 440 300 {}
N 180 300 380 300 {}
N 180 240 180 300 {}
N 180 240 200 240 {}
N 40 300 40 360 {}
N 40 300 100 300 {}
N 100 260 140 260 {}
N 20 260 100 260 {}
N 100 260 100 300 {}
N 100 160 100 260 {}
N 140 200 200 200 {}
N 390 130 390 220 {}
N 320 220 390 220 {}
N 390 130 400 130 {}
N 140 130 390 130 {}
N 20 100 100 100 {}
C {n2s_iopin.sym} 520 300 0 1 {name=n2s_p9 lab=Va sim_pinnumber=1}
C {n2s_vdd_pin.sym} 100 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 20 260 0 0 {name=n2s_p8 lab=Vb sim_pinnumber=3}
C {n2s_pmos3__t1.sym} 140 100 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 100 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_SE.sym} 200 170 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_vsrc__t1.sym} 120 200 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_res_v__t1.sym} 90 300 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_diode_v__t1.sym} 90 360 0 0 {name=D1 model=diode format="@name @@a @@k @model"}
C {n2s_res_v__t1.sym} 30 360 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 370 360 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_diode_v__t1.sym} 470 360 0 0 {name=D2 model=diode format="@name @@a @@k @model"}
C {n2s_vdd.sym} 440 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 40 420 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 100 420 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 380 420 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 480 420 0 0 {name=n2s_r6 lab=0}
C {n2s_lab.sym} 20 100 0 0 {name=n2s_n7 lab=VDD}
