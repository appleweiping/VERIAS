v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 720 620 720 630 {lab=VSS}
N 120 380 120 390 {lab=VSS}
N 670 590 680 590 {lab=net13}
N 670 550 670 590 {lab=net13}
N 670 550 720 550 {lab=net13}
N 720 550 720 560 {lab=net13}
N 720 380 720 550 {lab=net13}
N 450 100 690 100 {lab=net12}
N 690 100 690 150 {lab=net12}
N 690 150 720 150 {lab=net12}
N 720 140 720 150 {lab=net12}
N 720 150 720 320 {lab=net12}
N 150 120 390 120 {lab=net11}
N 150 120 150 150 {lab=net11}
N 120 150 150 150 {lab=net11}
N 120 310 120 320 {lab=net11}
N 70 350 80 350 {lab=net11}
N 70 310 70 350 {lab=net11}
N 70 310 120 310 {lab=net11}
N 120 150 120 310 {lab=net11}
N 120 140 120 150 {lab=net11}
N 380 70 380 100 {lab=Vout+}
N 380 100 390 100 {lab=Vout+}
N 380 60 380 70 {lab=Vout+}
N 380 60 720 60 {lab=Vout+}
N 120 70 380 70 {lab=Vout+}
N 120 70 120 80 {lab=Vout+}
N 720 60 720 80 {lab=Vout+}
N 720 40 720 60 {lab=Vout+}
C {n2s_iopin.sym} 720 40 0 0 {name=n2s_p1 lab=Vout+}
C {n2s_iopin.sym} 40 40 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 390 80 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_npn.sym} 680 560 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_npn.sym} 80 320 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 710 80 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 710 320 0 0 {name=R3 disp=R3 value=""}
C {n2s_res_v.sym} 110 80 0 0 {name=R1 disp=R1 value=""}
C {n2s_gnd.sym} 720 630 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g4 lab=VSS}
