v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 180 110 {}
N 180 110 180 300 {}
N 180 300 280 300 {}
N 280 300 280 330 {}
N 280 280 280 300 {}
N 40 360 240 360 {}
N 280 150 360 150 {}
N 280 150 280 220 {}
N 280 140 280 150 {}
N 40 270 120 270 {}
N 120 250 120 270 {}
N 120 250 240 250 {}
N 80 160 120 160 {}
N 120 160 120 190 {}
N 120 140 120 160 {}
N 40 220 80 220 {}
N 280 390 280 400 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 400 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 360 0 0 {name=n2s_p7 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 360 150 0 1 {name=n2s_p8 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 40 220 0 0 {name=n2s_p6 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 80 160 0 0 {name=n2s_p4 lab=IB1 sim_pinnumber=6}
C {n2s_iopin.sym} 40 270 0 0 {name=n2s_p5 lab=IB2 sim_pinnumber=7}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 190 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 220 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 330 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab_below.sym} 280 300 0 0 {name=n2s_n9 lab=net012}
