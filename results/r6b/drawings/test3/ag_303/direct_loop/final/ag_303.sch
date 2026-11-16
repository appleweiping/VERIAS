v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 340 300 340 {}
N 240 60 300 60 {}
N 180 30 180 170 {}
N 140 170 180 170 {}
N 10 310 260 310 {}
N 20 90 60 90 {}
N 20 90 20 270 {}
N 20 270 300 270 {}
N 70 230 100 230 {}
N 100 230 260 230 {}
N 100 200 100 230 {}
N 300 270 300 280 {}
N 300 260 300 270 {}
N 300 160 360 160 {}
N 300 160 300 200 {}
N 300 120 300 160 {}
N 100 130 130 130 {}
N 100 130 100 140 {}
N 100 120 100 130 {}
C {n2s_vdd_pin.sym} 100 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 300 340 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 10 310 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 360 160 0 1 {name=n2s_p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 180 30 0 0 {name=n2s_p6 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 130 130 0 1 {name=n2s_p7 lab=IB1 sim_pinnumber=6}
C {n2s_iopin.sym} 70 230 0 0 {name=n2s_p8 lab=IB2 sim_pinnumber=7}
C {n2s_pmos3__t1.sym} 60 60 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3_fv__t1.sym} 140 140 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 300 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_res_v__t1.sym} 290 60 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 260 200 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 260 280 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_lab.sym} 240 60 0 0 {name=n2s_n9 lab=VDD}
C {n2s_lab.sym} 240 340 0 0 {name=n2s_n10 lab=VSS}
