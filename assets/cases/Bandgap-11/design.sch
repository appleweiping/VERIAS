v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 360 240 370 {lab=VSS}
N 120 360 120 370 {lab=VSS}
N 340 230 350 230 {lab=Vout+}
N 240 110 240 120 {lab=Vout+}
N 120 110 120 120 {lab=Vout+}
N 240 290 240 300 {lab=net13}
N 240 270 240 290 {lab=net13}
N 190 290 240 290 {lab=net13}
N 190 290 190 330 {lab=net13}
N 190 330 200 330 {lab=net13}
N 410 230 420 230 {lab=net12}
N 420 190 420 230 {lab=net12}
N 240 190 420 190 {lab=net12}
N 240 180 240 190 {lab=net12}
N 240 190 240 210 {lab=net12}
N 110 370 120 370 {lab=VSS}
N 120 370 180 370 {lab=VSS}
N 180 370 240 370 {lab=VSS}
N 240 370 250 370 {lab=VSS}
N 120 180 120 290 {lab=net11}
N 120 290 120 300 {lab=net11}
N 120 290 170 290 {lab=net11}
N 160 330 170 330 {lab=net11}
N 170 280 170 290 {lab=net11}
N 170 280 350 280 {lab=net11}
N 170 290 170 330 {lab=net11}
N 350 250 350 280 {lab=net11}
C {n2s_iopin.sym} 340 230 0 0 {name=n2s_p1 lab=Vout+}
C {n2s_iopin.sym} 250 410 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 350 210 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_npn.sym} 200 300 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_npn.sym} 160 300 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 230 120 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 230 210 0 0 {name=R3 disp=R3 value=""}
C {n2s_res_v.sym} 110 120 0 0 {name=R1 disp=R1 value=""}
C {n2s_lab_pin.sym} 240 110 0 0 {name=n2s_l3 lab=Vout+}
C {n2s_lab_pin.sym} 120 110 0 0 {name=n2s_l4 lab=Vout+}
C {n2s_gnd.sym} 180 370 0 0 {name=n2s_g5 lab=VSS}
