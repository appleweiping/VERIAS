v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 150 280 210 {}
N 280 140 280 150 {}
N 280 210 280 220 {}
N 280 150 290 150 {}
N 290 140 290 150 {}
N 290 140 320 140 {}
N 280 210 320 210 {}
N 320 210 320 310 {}
N 280 310 320 310 {}
N 280 310 280 360 {}
N 280 280 280 290 {}
N 120 290 280 290 {}
N 120 280 120 290 {}
N 120 290 120 360 {}
N 120 140 120 150 {}
N 160 110 240 110 {}
N 160 110 160 150 {}
N 120 150 160 150 {}
N 120 150 120 220 {}
N 40 250 80 250 {}
N 40 110 80 110 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=p6 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 320 140 0 1 {name=p7 lab=VOUT sim_pinnumber=4}
C {n2s_iopin.sym} 40 110 0 0 {name=p5 lab=VB sim_pinnumber=5}
C {n2s_pmos3.sym} 80 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 270 220 0 0 {name=RF model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 360 0 0 {name=RS1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 360 0 0 {name=RD2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 280 430 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 120 290 0 0 {name=n8 lab=net1}
C {n2s_lab.sym} 120 150 0 0 {name=n9 lab=net5}
