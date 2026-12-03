v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 140 130 200 130 {lab=net38}
N 200 130 260 130 {lab=net38}
N 200 130 200 210 {lab=net38}
N 100 160 100 210 {lab=net38}
N 100 210 200 210 {lab=net38}
N 100 210 100 280 {lab=net38}
N 300 160 300 200 {lab=net88}
N 300 200 300 280 {lab=net88}
N 300 200 400 200 {lab=net88}
N 400 130 400 200 {lab=net88}
N 400 130 460 130 {lab=net88}
N 10 310 60 310 {lab=Vin1}
N 340 310 400 310 {lab=Vin2}
N 10 430 160 430 {lab=Vbias}
N 420 380 460 380 {lab=Vbias}
N 500 160 500 260 {lab=Vout}
N 400 260 500 260 {lab=Vout}
N 500 260 600 260 {lab=Vout}
N 600 260 690 260 {lab=Vout}
N 690 260 770 260 {lab=Vout}
N 500 260 500 350 {lab=Vout}
N 600 260 600 350 {lab=Vout}
N 690 260 690 350 {lab=Vout}
N 100 60 100 100 {lab=VDD}
N 300 60 300 100 {lab=VDD}
N 500 60 500 100 {lab=VDD}
N 200 460 200 490 {lab=VSS}
N 500 410 500 490 {lab=VSS}
N 600 410 600 490 {lab=VSS}
N 690 410 690 490 {lab=VSS}
N 100 340 100 370 {lab=net33}
N 100 370 200 370 {lab=net33}
N 200 370 300 370 {lab=net33}
N 200 370 200 400 {lab=net33}
N 300 340 300 370 {lab=net33}
N 100 60 300 60 {lab=VDD}
N 300 60 500 60 {lab=VDD}
N 200 490 440 490 {lab=VSS}
N 440 490 500 490 {lab=VSS}
N 500 490 600 490 {lab=VSS}
N 600 490 690 490 {lab=VSS}
C {n2s_iopin.sym} 10 630 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 100 630 0 0 {name=n2s_p2 lab=VSS}
C {n2s_ipin.sym} 10 430 0 0 {name=n2s_p3 lab=Vbias}
C {n2s_ipin.sym} 10 310 0 0 {name=n2s_p4 lab=Vin1}
C {n2s_ipin.sym} 400 310 0 1 {name=n2s_p5 lab=Vin2}
C {n2s_opin.sym} 770 260 0 1 {name=n2s_p6 lab=Vout}
C {n2s_nmos3.sym} 340 280 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 350 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 460 100 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 100 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 280 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 590 350 0 0 {name=CL disp=CL value=""}
C {n2s_pmos3.sym} 260 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 160 400 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 390 200 0 0 {name=Cm disp=Cm value=""}
C {n2s_res_v.sym} 680 350 0 0 {name=R1 disp=R1 value=""}
C {n2s_lab_pin.sym} 420 380 0 1 {name=n2s_l7 lab=Vbias}
C {n2s_vdd.sym} 300 60 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 440 490 0 0 {name=n2s_g9 lab=VSS}
