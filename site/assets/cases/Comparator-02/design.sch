v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -260 90 -200 90 {lab=CLK_2}
N 520 90 580 90 {lab=CLK_1}
N -160 120 -160 140 {lab=net42}
N -160 140 0 140 {lab=net42}
N 0 120 0 140 {lab=net42}
N 0 140 0 160 {lab=net42}
N 0 160 0 240 {lab=net42}
N -90 160 0 160 {lab=net42}
N 0 160 220 160 {lab=net42}
N 220 90 220 160 {lab=net42}
N 220 160 220 270 {lab=net42}
N 220 90 280 90 {lab=net42}
N 220 270 280 270 {lab=net42}
N 480 120 480 140 {lab=net43}
N 320 140 480 140 {lab=net43}
N 320 120 320 140 {lab=net43}
N 320 140 320 160 {lab=net43}
N 320 160 320 200 {lab=net43}
N 320 200 320 240 {lab=net43}
N 320 160 410 160 {lab=net43}
N 100 200 320 200 {lab=net43}
N 100 90 100 200 {lab=net43}
N 100 200 100 270 {lab=net43}
N 40 90 100 90 {lab=net43}
N 40 270 100 270 {lab=net43}
N -110 380 -40 380 {lab=Inn}
N 360 380 430 380 {lab=Inp}
N 50 540 120 540 {lab=CLK_3}
N -160 0 -160 60 {lab=VDD}
N 0 0 0 60 {lab=VDD}
N 320 0 320 60 {lab=VDD}
N 480 0 480 60 {lab=VDD}
N -90 220 -90 240 {lab=VSS}
N 160 570 160 620 {lab=VSS}
N 410 220 410 240 {lab=VSS}
N 0 410 0 460 {lab=net39}
N 0 460 160 460 {lab=net39}
N 160 460 320 460 {lab=net39}
N 160 460 160 510 {lab=net39}
N 320 410 320 460 {lab=net39}
N 0 300 0 350 {lab=net44}
N 320 300 320 350 {lab=net48}
N -160 0 0 0 {lab=VDD}
N 0 0 160 0 {lab=VDD}
N 160 0 320 0 {lab=VDD}
N 320 0 480 0 {lab=VDD}
C {n2s_iopin.sym} -260 760 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} -170 760 0 0 {name=n2s_p2 lab=VSS}
C {n2s_ipin.sym} 580 90 0 1 {name=n2s_p3 lab=CLK_1}
C {n2s_ipin.sym} -260 90 0 0 {name=n2s_p4 lab=CLK_2}
C {n2s_ipin.sym} 50 540 0 0 {name=n2s_p5 lab=CLK_3}
C {n2s_ipin.sym} -110 380 0 0 {name=n2s_p6 lab=Inn}
C {n2s_ipin.sym} 430 380 0 1 {name=n2s_p7 lab=Inp}
C {n2s_pmos3.sym} -200 60 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 40 60 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 280 60 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 60 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} -80 220 2 0 {name=CL_2 disp=CL_2 value=""}
C {n2s_cap_v.sym} 400 160 0 0 {name=CL_1 disp=CL_1 value=""}
C {n2s_nmos3.sym} 40 240 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 280 240 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} -40 350 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 360 350 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 120 510 0 0 {name=Mui1 disp=Mui1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} -90 240 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 410 240 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 160 620 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 160 0 0 0 {name=n2s_v11 lab=VDD}
