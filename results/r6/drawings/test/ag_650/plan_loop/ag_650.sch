v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 280 120 350 {}
N 120 350 280 350 {}
N 440 280 440 350 {}
N 280 350 440 350 {}
N 280 350 280 360 {}
N 120 140 120 210 {}
N 120 210 120 220 {}
N 120 210 160 210 {}
N 160 210 160 250 {}
N 160 250 400 250 {}
N 440 140 440 210 {}
N 440 210 450 210 {}
N 450 210 450 220 {}
N 450 220 520 220 {}
N 440 210 440 220 {}
N 40 250 80 250 {}
N 280 420 280 430 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=p4 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 520 220 0 1 {name=p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_res_v.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 360 0 0 {name=R6 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 120 210 0 0 {name=n6 lab=net5}
C {n2s_lab.sym} 280 350 0 0 {name=n7 lab=net7}
