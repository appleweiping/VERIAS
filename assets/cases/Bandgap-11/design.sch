v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 60 350 60 {lab=Vout+}
N 100 60 100 90 {lab=Vout+}
N 310 60 310 90 {lab=Vout+}
N 170 120 190 120 {lab=Vout+}
N 170 60 170 120 {lab=Vout+}
N 170 140 190 140 {lab=net11}
N 170 140 170 180 {lab=net11}
N 100 180 170 180 {lab=net11}
N 100 150 100 220 {lab=net11}
N 50 250 60 250 {lab=net11}
N 50 200 50 250 {lab=net11}
N 50 200 100 200 {lab=net11}
N 100 280 100 320 {lab=VSS}
N 250 120 270 120 {lab=net12}
N 270 120 270 210 {lab=net12}
N 270 210 310 210 {lab=net12}
N 310 150 310 230 {lab=net12}
N 310 290 310 320 {lab=net13}
N 260 350 270 350 {lab=net13}
N 260 310 260 350 {lab=net13}
N 260 310 310 310 {lab=net13}
N 310 380 310 400 {lab=VSS}
C {n2s_opin.sym} 350 60 0 1 {name=n2s_p1 lab=Vout+}
C {n2s_iopin.sym} 70 320 0 0 {name=n2s_p2 lab=VSS}
C {n2s_res_v.sym} 90 90 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 60 220 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_sub3.sym} 190 100 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 300 90 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 300 230 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 270 320 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_gnd.sym} 100 320 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 310 400 0 0 {name=n2s_g4 lab=VSS}
