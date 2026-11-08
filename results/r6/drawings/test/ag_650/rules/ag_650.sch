v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 280 280 290 {}
N 440 280 440 290 {}
N 280 290 440 290 {}
N 120 210 120 220 {}
N 120 210 240 210 {}
N 240 210 240 290 {}
N 240 290 280 290 {}
N 350 250 400 250 {}
N 350 190 350 250 {}
N 280 190 350 190 {}
N 280 190 280 220 {}
N 280 140 280 190 {}
N 440 140 440 150 {}
N 440 150 440 220 {}
N 440 150 470 150 {}
N 470 140 470 150 {}
N 470 140 480 140 {}
N 330 210 360 210 {}
N 330 210 330 250 {}
N 320 250 330 250 {}
N 120 280 120 290 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 360 210 0 1 {name=p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 480 140 0 1 {name=p5 lab=VOUT1 sim_pinnumber=4}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 80 0 1 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 220 0 0 {name=R6 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 280 190 0 0 {name=n6 lab=net5}
C {n2s_lab.sym} 280 290 0 0 {name=n7 lab=net7}
