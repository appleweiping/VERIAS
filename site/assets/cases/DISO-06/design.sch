v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 660 100 660 110 {lab=VDD}
N 230 100 230 110 {lab=VDD}
N 410 100 410 110 {lab=VDD}
N 660 370 660 380 {lab=VSS}
N 790 280 790 290 {lab=VSS}
N 310 370 310 380 {lab=VSS}
N 720 280 720 290 {lab=VSS}
N 140 250 150 250 {lab=Vin1}
N 500 90 500 250 {lab=Vin2}
N 490 250 500 250 {lab=Vin2}
N 270 140 280 140 {lab=net38}
N 190 180 230 180 {lab=net38}
N 190 180 190 220 {lab=net38}
N 230 170 230 180 {lab=net38}
N 230 180 280 180 {lab=net38}
N 280 140 280 180 {lab=net38}
N 280 140 370 140 {lab=net38}
N 410 210 450 210 {lab=net88}
N 410 170 410 210 {lab=net88}
N 450 210 450 220 {lab=net88}
N 450 210 510 210 {lab=net88}
N 510 210 510 220 {lab=net88}
N 510 220 520 220 {lab=net88}
N 520 220 530 220 {lab=net88}
N 520 140 520 220 {lab=net88}
N 520 140 620 140 {lab=net88}
N 610 340 620 340 {lab=Vbias}
N 610 340 610 390 {lab=Vbias}
N 350 340 610 340 {lab=Vbias}
N 660 220 660 310 {lab=Vout}
N 790 200 790 220 {lab=Vout}
N 790 200 810 200 {lab=Vout}
N 720 200 790 200 {lab=Vout}
N 590 220 660 220 {lab=Vout}
N 660 200 660 220 {lab=Vout}
N 720 200 720 220 {lab=Vout}
N 660 170 660 200 {lab=Vout}
N 660 200 720 200 {lab=Vout}
N 310 300 310 310 {lab=net33}
N 190 300 310 300 {lab=net33}
N 190 280 190 300 {lab=net33}
N 310 290 310 300 {lab=net33}
N 310 290 450 290 {lab=net33}
N 450 280 450 290 {lab=net33}
C {n2s_iopin.sym} 610 390 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 140 250 0 0 {name=n2s_p2 lab=Vin1}
C {n2s_iopin.sym} 500 90 0 0 {name=n2s_p3 lab=Vin2}
C {n2s_iopin.sym} 810 200 0 1 {name=n2s_p4 lab=Vout}
C {n2s_iopin.sym} 110 90 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 110 120 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 490 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 620 310 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 620 110 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 110 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 150 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 780 220 0 0 {name=CL disp=CL value=""}
C {n2s_pmos3.sym} 370 110 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 350 310 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_h.sym} 530 210 0 0 {name=Cm disp=Cm value=""}
C {n2s_res_v.sym} 710 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_gnd.sym} 660 380 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 660 100 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 230 100 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 790 290 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 410 100 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 310 380 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 720 290 0 0 {name=n2s_g13 lab=VSS}
