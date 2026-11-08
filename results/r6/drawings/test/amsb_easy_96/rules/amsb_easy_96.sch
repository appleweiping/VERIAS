v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 110 400 110 {}
N 160 110 230 110 {}
N 120 280 120 350 {}
N 120 350 230 350 {}
N 230 110 230 290 {}
N 440 280 440 290 {}
N 230 290 440 290 {}
N 230 290 230 350 {}
N 230 350 280 350 {}
N 280 350 280 360 {}
N 440 140 440 150 {}
N 440 150 440 220 {}
N 440 150 460 150 {}
N 460 140 460 150 {}
N 460 140 480 140 {}
N 120 140 120 160 {}
N 120 160 120 220 {}
N 120 160 160 160 {}
N 480 250 520 250 {}
N 40 250 80 250 {}
N 200 390 240 390 {}
N 280 420 280 430 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 430 0 0 {name=p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 250 0 1 {name=p6 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 160 160 0 1 {name=p7 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 480 140 0 1 {name=p8 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 200 390 0 0 {name=p4 lab=VB1 sim_pinnumber=7}
C {n2s_pmos3.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 220 0 1 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=M5 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_lab.sym} 230 110 0 0 {name=n9 lab=net017}
