v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 70 280 80 {lab=VDD}
N 280 480 280 490 {lab=VSS}
N 370 70 370 80 {lab=net44}
N 410 110 420 110 {lab=net44}
N 120 70 120 80 {lab=net45}
N 70 110 80 110 {lab=net45}
N 220 450 220 500 {lab=Vin}
N 220 450 240 450 {lab=Vin}
N 280 140 280 250 {lab=net38}
N 340 240 370 240 {lab=net39}
N 340 240 340 280 {lab=net39}
N 320 280 340 280 {lab=net39}
N 370 240 370 250 {lab=net39}
N 370 140 370 240 {lab=net39}
N 120 150 120 250 {lab=net43}
N 120 150 150 150 {lab=net43}
N 150 110 150 150 {lab=net43}
N 150 110 240 110 {lab=net43}
N 120 140 120 150 {lab=net43}
N 280 310 280 320 {lab=Vont}
N 280 330 370 330 {lab=Vont}
N 370 310 370 330 {lab=Vont}
N 370 330 430 330 {lab=Vont}
N 280 330 280 420 {lab=Vont}
N 280 320 280 330 {lab=Vont}
N 120 320 280 320 {lab=Vont}
N 120 310 120 320 {lab=Vont}
C {n2s_iopin.sym} 220 500 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 430 330 0 1 {name=n2s_p2 lab=Vont}
C {n2s_iopin.sym} 20 70 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 20 100 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 320 250 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 420 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 80 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 410 80 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 80 80 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 110 250 0 0 {name=C2 disp=C2 value=""}
C {n2s_cap_v.sym} 360 250 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 280 490 0 0 {name=n2s_g5 lab=VSS}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_v6 lab=VDD}
C {n2s_lab_pin.sym} 370 70 0 0 {name=n2s_l7 lab=net44}
C {n2s_lab_pin.sym} 420 110 0 0 {name=n2s_l8 lab=net44}
C {n2s_lab_pin.sym} 120 70 0 0 {name=n2s_l9 lab=net45}
C {n2s_lab_pin.sym} 70 110 0 1 {name=n2s_l10 lab=net45}
