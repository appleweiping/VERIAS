v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 50 100 70 {lab=net45}
N 40 50 100 50 {lab=net45}
N 40 50 40 100 {lab=net45}
N 40 100 60 100 {lab=net45}
N 280 210 280 230 {lab=net44}
N 220 210 280 210 {lab=net44}
N 220 210 220 260 {lab=net44}
N 220 260 240 260 {lab=net44}
N 60 470 480 470 {lab=Vin}
N 420 20 520 20 {lab=VDD}
N 520 20 520 100 {lab=VDD}
N 520 500 520 540 {lab=VSS}
N 180 230 180 410 {lab=Vont}
N 180 410 360 410 {lab=Vont}
N 360 390 360 410 {lab=Vont}
N 360 410 520 410 {lab=Vont}
N 520 320 520 410 {lab=Vont}
N 520 410 520 440 {lab=Vont}
N 520 410 580 410 {lab=Vont}
N 520 160 520 260 {lab=net38}
N 280 290 360 290 {lab=net39}
N 360 290 480 290 {lab=net39}
N 360 290 360 330 {lab=net39}
N 100 130 180 130 {lab=net43}
N 180 130 480 130 {lab=net43}
N 180 130 180 170 {lab=net43}
C {n2s_iopin.sym} 60 680 0 0 {name=n2s_p1 lab=VDD}
C {n2s_opin.sym} 580 410 0 1 {name=n2s_p2 lab=Vont}
C {n2s_ipin.sym} 60 470 0 0 {name=n2s_p3 lab=Vin}
C {n2s_iopin.sym} 150 680 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 60 70 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 480 100 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 170 170 0 0 {name=C2 disp=C2 value=""}
C {n2s_nmos3.sym} 240 230 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 480 260 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 350 330 0 0 {name=C1 disp=C1 value=""}
C {n2s_nmos3.sym} 480 440 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 420 20 0 0 {name=n2s_v5 lab=VDD}
C {n2s_gnd.sym} 520 540 0 0 {name=n2s_g6 lab=VSS}
