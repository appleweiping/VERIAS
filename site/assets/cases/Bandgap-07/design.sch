v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 430 320 440 {lab=VSS}
N 120 430 120 440 {lab=VSS}
N 320 350 320 360 {lab=net14}
N 270 360 320 360 {lab=net14}
N 270 360 270 400 {lab=net14}
N 270 400 280 400 {lab=net14}
N 320 360 320 370 {lab=net14}
N 320 250 320 290 {lab=net12}
N 320 190 320 250 {lab=net12}
N 250 250 320 250 {lab=net12}
N 290 120 290 230 {lab=Vref}
N 250 230 290 230 {lab=Vref}
N 290 230 340 230 {lab=Vref}
N 290 120 320 120 {lab=Vref}
N 320 120 320 130 {lab=Vref}
N 120 120 290 120 {lab=Vref}
N 120 120 120 130 {lab=Vref}
N 120 360 120 370 {lab=net13}
N 120 360 170 360 {lab=net13}
N 170 360 170 400 {lab=net13}
N 160 400 170 400 {lab=net13}
N 120 230 120 360 {lab=net13}
N 120 230 190 230 {lab=net13}
N 120 190 120 230 {lab=net13}
N 110 440 120 440 {lab=VSS}
N 120 440 220 440 {lab=VSS}
N 220 440 320 440 {lab=VSS}
N 320 440 330 440 {lab=VSS}
C {n2s_iopin.sym} 340 230 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 80 120 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 250 210 0 1 {name=XU1 disp=XU1 model=opamp}
C {n2s_npn.sym} 280 370 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_npn.sym} 160 370 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 110 130 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 310 130 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 310 290 0 0 {name=R3 disp=R3 value=""}
C {n2s_gnd.sym} 220 440 0 0 {name=n2s_g3 lab=VSS}
