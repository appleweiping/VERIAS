v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 130 130 200 130 {}
N 130 250 200 250 {}
N 400 250 480 250 {}
N 400 310 400 340 {}
N 400 250 400 310 {}
N 400 220 400 250 {}
N 380 310 400 310 {}
N 240 310 320 310 {}
N 240 310 240 340 {}
N 240 280 240 310 {}
N 240 190 360 190 {}
N 240 190 240 220 {}
N 240 160 240 190 {}
N 400 140 400 160 {}
N 240 80 240 100 {}
C {n2s_vdd_pin.sym} 240 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 240 400 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 130 250 0 0 {name=n2s_p5 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 480 250 0 1 {name=n2s_p7 lab=VOUT sim_pinnumber=4}
C {n2s_iopin.sym} 130 130 0 0 {name=n2s_p6 lab=VB sim_pinnumber=5}
C {n2s_pmos3.sym} 200 100 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 220 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 230 340 0 0 {name=RS1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 160 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 390 340 0 0 {name=RD2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 320 300 0 0 {name=RF model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 140 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 400 400 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 300 190 0 0 {name=n2s_n8 lab=net5}
C {n2s_lab.sym} 250 310 0 0 {name=n2s_n9 lab=net1}
