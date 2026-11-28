v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 60 360 60 {lab=Vref}
N 220 60 220 90 {lab=Vref}
N 330 60 330 90 {lab=Vref}
N 70 120 80 120 {lab=Vref}
N 70 60 70 120 {lab=Vref}
N 70 140 80 140 {lab=net12}
N 70 140 70 360 {lab=net12}
N 70 360 270 360 {lab=net12}
N 270 210 270 360 {lab=net12}
N 270 210 330 210 {lab=net12}
N 330 150 330 230 {lab=net12}
N 220 150 220 220 {lab=net13}
N 140 120 160 120 {lab=net13}
N 160 120 160 180 {lab=net13}
N 160 180 220 180 {lab=net13}
N 170 250 180 250 {lab=net13}
N 170 200 170 250 {lab=net13}
N 170 200 220 200 {lab=net13}
N 220 280 220 320 {lab=VSS}
N 330 290 330 320 {lab=net14}
N 280 350 290 350 {lab=net14}
N 280 310 280 350 {lab=net14}
N 280 310 330 310 {lab=net14}
N 330 380 330 400 {lab=VSS}
C {n2s_opin.sym} 360 60 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 190 320 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 80 100 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 210 90 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 180 220 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 320 90 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 320 230 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 290 320 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_gnd.sym} 220 320 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 330 400 0 0 {name=n2s_g4 lab=VSS}
