v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 60 540 60 {lab=VDD}
N 120 60 120 80 {lab=VDD}
N 280 60 280 80 {lab=VDD}
N 540 60 540 80 {lab=VDD}
N 120 80 120 110 {lab=VDD}
N 280 80 280 110 {lab=VDD}
N 540 80 540 110 {lab=VDD}
N 120 140 120 180 {lab=net38}
N 160 110 240 110 {lab=net38}
N 160 110 160 160 {lab=net38}
N 120 160 160 160 {lab=net38}
N 280 140 280 180 {lab=net88}
N 280 180 410 180 {lab=net88}
N 380 110 380 180 {lab=net88}
N 380 110 500 110 {lab=net88}
N 120 210 120 240 {lab=net33}
N 280 210 280 240 {lab=net33}
N 120 240 120 260 {lab=net33}
N 120 260 280 260 {lab=net33}
N 280 240 280 260 {lab=net33}
N 200 260 200 280 {lab=net33}
N 200 310 200 340 {lab=VSS}
N 200 340 200 360 {lab=VSS}
N 200 360 250 360 {lab=VSS}
N 540 310 540 340 {lab=VSS}
N 540 340 540 360 {lab=VSS}
N 240 310 500 310 {lab=Vbias}
N 360 310 360 360 {lab=Vbias}
N 40 210 80 210 {lab=Vin1}
N 320 210 360 210 {lab=Vin2}
N 540 140 540 280 {lab=Vout}
N 470 180 540 180 {lab=Vout}
N 540 180 730 180 {lab=Vout}
N 610 180 610 200 {lab=Vout}
N 680 180 680 200 {lab=Vout}
N 610 260 610 280 {lab=VSS}
N 680 260 680 280 {lab=VSS}
C {n2s_iopin.sym} 100 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 250 360 0 1 {name=n2s_p2 lab=VSS}
C {n2s_ipin.sym} 360 360 0 0 {name=n2s_p3 lab=Vbias}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p4 lab=Vin1}
C {n2s_ipin.sym} 360 210 0 1 {name=n2s_p5 lab=Vin2}
C {n2s_opin.sym} 730 180 0 1 {name=n2s_p6 lab=Vout}
C {n2s_pmos4.sym} 160 80 0 1 {name=M3 disp=M3 model=pmos}
C {n2s_pmos4.sym} 240 80 0 0 {name=M4 disp=M4 model=pmos}
C {n2s_nmos4.sym} 80 180 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 320 180 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_nmos4.sym} 240 280 0 1 {name=M5 disp=M5 model=nmos}
C {n2s_pmos4.sym} 500 80 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 500 280 0 0 {name=M6 disp=M6 model=nmos}
C {n2s_cap_h.sym} 410 170 0 0 {name=Cm disp=Cm value=""}
C {n2s_res_v.sym} 600 200 0 0 {name=R1 disp=R1 value=""}
C {n2s_cap_v.sym} 670 200 0 0 {name=CL disp=CL value=""}
C {n2s_vdd.sym} 200 60 0 0 {name=n2s_v7 lab=VDD}
C {n2s_gnd.sym} 200 360 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 540 360 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 610 280 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 680 280 0 0 {name=n2s_g11 lab=VSS}
