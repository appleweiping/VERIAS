v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 450 320 450 {}
N 320 420 320 450 {}
N 220 450 220 460 {}
N 120 450 220 450 {}
N 120 420 120 450 {}
N 320 310 320 360 {}
N 250 310 320 310 {}
N 320 240 320 310 {}
N 120 240 120 310 {}
N 120 310 190 310 {}
N 120 310 120 360 {}
N 370 110 400 110 {}
N 320 160 320 180 {}
N 370 110 370 160 {}
N 320 160 370 160 {}
N 320 140 320 160 {}
N 360 110 370 110 {}
N 40 110 70 110 {}
N 70 110 80 110 {}
N 120 140 120 160 {}
N 70 110 70 160 {}
N 70 160 120 160 {}
N 120 160 120 180 {}
N 250 210 280 210 {}
N 160 210 250 210 {}
N 240 190 250 190 {}
N 250 190 250 210 {}
N 40 490 180 490 {}
N 360 390 400 390 {}
N 40 390 80 390 {}
N 220 520 220 530 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 530 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p6 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 400 390 0 1 {name=n2s_p7 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 110 0 0 {name=n2s_p8 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 400 110 0 1 {name=n2s_p9 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 490 0 0 {name=n2s_p4 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 240 190 0 0 {name=n2s_p5 lab=VB2 sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 360 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 180 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 180 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 250 300 0 1 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 360 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 360 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 460 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 120 310 0 0 {name=n2s_n10 lab=net014}
C {n2s_lab.sym} 220 450 0 0 {name=n2s_n11 lab=net016}
C {n2s_lab.sym} 320 310 0 0 {name=n2s_n12 lab=net017}
