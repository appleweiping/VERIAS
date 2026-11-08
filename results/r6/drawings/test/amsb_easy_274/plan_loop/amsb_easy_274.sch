v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 140 440 340 {}
N 440 340 450 340 {}
N 450 340 450 350 {}
N 440 350 450 350 {}
N 450 350 470 350 {}
N 470 350 470 360 {}
N 470 360 520 360 {}
N 410 350 440 350 {}
N 410 350 410 390 {}
N 310 390 410 390 {}
N 440 350 440 360 {}
N 120 140 120 150 {}
N 160 110 400 110 {}
N 160 110 160 150 {}
N 120 150 160 150 {}
N 120 150 120 220 {}
N 120 280 120 350 {}
N 120 350 120 360 {}
N 120 350 170 350 {}
N 170 350 170 390 {}
N 170 390 250 390 {}
N 40 250 80 250 {}
N 40 110 80 110 {}
N 440 420 440 430 {}
N 120 420 120 430 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 250 0 0 {name=p6 lab=VIN sim_pinnumber=3}
C {n2s_opin.sym} 520 360 0 1 {name=p7 lab=VOUT sim_pinnumber=4}
C {n2s_ipin.sym} 40 110 0 0 {name=p5 lab=VB sim_pinnumber=5}
C {n2s_pmos3.sym} 80 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 360 0 0 {name=RS1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 250 380 0 0 {name=RF model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 360 0 0 {name=RD2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 440 430 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 120 350 0 0 {name=n8 lab=net1}
C {n2s_lab.sym} 120 150 0 0 {name=n9 lab=net5}
