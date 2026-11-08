v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 150 280 210 {}
N 280 140 280 150 {}
N 120 210 280 210 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 280 150 310 150 {}
N 310 140 310 150 {}
N 310 140 320 140 {}
N 120 280 120 300 {}
N 80 300 120 300 {}
N 40 250 80 250 {}
N 280 280 280 290 {}
N 320 250 330 250 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 80 300 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 320 140 0 1 {name=p4 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 40 250 0 0 {name=p3 lab=VB1 sim_pinnumber=5}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 220 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 330 250 0 0 {name=n6 lab=VIN1}
