v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 300 430 300 490 {}
N 300 430 360 430 {}
N 240 430 300 430 {}
N 340 360 340 380 {}
N 340 380 400 380 {}
N 300 380 340 380 {}
N 300 360 300 380 {}
N 400 380 400 400 {}
N 400 260 400 380 {}
N 300 280 300 300 {}
N 340 280 340 300 {}
N 300 280 340 280 {}
N 200 280 300 280 {}
N 200 280 200 400 {}
N 200 260 200 280 {}
N 380 330 460 330 {}
N 460 230 460 330 {}
N 460 230 480 230 {}
N 440 230 460 230 {}
N 140 330 260 330 {}
N 140 230 140 330 {}
N 140 230 160 230 {}
N 120 230 140 230 {}
N 400 180 480 180 {}
N 400 180 400 200 {}
N 400 160 400 180 {}
N 280 130 360 130 {}
N 240 130 280 130 {}
N 280 130 280 180 {}
N 200 180 280 180 {}
N 200 180 200 200 {}
N 200 160 200 180 {}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 200 460 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 120 230 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 480 230 0 1 {name=n2s_p6 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 480 180 0 1 {name=n2s_p7 lab=IOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 300 490 0 0 {name=n2s_p8 lab=VB1 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 240 100 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 360 100 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 200 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 440 200 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 260 300 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 380 300 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 400 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 400 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 400 460 0 0 {name=n2s_r4 lab=VSS}
