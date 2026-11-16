v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 160 {}
N 100 160 120 160 {}
N 80 160 100 160 {}
N 100 160 100 360 {}
N 100 360 200 360 {}
N 200 340 200 360 {}
N 200 250 200 280 {}
N 200 250 280 250 {}
N 200 240 200 250 {}
N 180 310 180 320 {}
N 180 310 200 310 {}
N 200 140 200 180 {}
N 40 110 80 110 {}
N 240 110 280 110 {}
N 240 210 280 210 {}
N 240 310 280 310 {}
N 200 70 200 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 320 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p8 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 280 250 0 1 {name=n2s_p9 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 280 310 0 1 {name=n2s_p5 lab=VB1 sim_pinnumber=5}
C {n2s_ipin.sym} 280 210 0 1 {name=n2s_p6 lab=VB2 sim_pinnumber=6}
C {n2s_ipin.sym} 280 110 0 1 {name=n2s_p7 lab=VB3 sim_pinnumber=7}
C {n2s_iopin.sym} 80 160 0 0 {name=n2s_p4 lab=IB1 sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 180 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos4__t1.sym} 240 280 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_vdd.sym} 200 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_note_net.sym} 205 156 0 0 {name=n2s_t10 txt=net07}
