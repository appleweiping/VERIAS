v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 720 620 720 630 {lab=VSS}
N 420 380 420 390 {lab=VSS}
N 670 590 680 590 {lab=net14}
N 670 550 670 590 {lab=net14}
N 670 550 720 550 {lab=net14}
N 720 550 720 560 {lab=net14}
N 720 380 720 550 {lab=net14}
N 420 300 420 320 {lab=net13}
N 370 350 380 350 {lab=net13}
N 370 300 370 350 {lab=net13}
N 370 300 420 300 {lab=net13}
N 420 150 420 300 {lab=net13}
N 420 140 420 150 {lab=net13}
N 390 150 420 150 {lab=net13}
N 390 100 390 150 {lab=net13}
N 150 100 390 100 {lab=net13}
N 80 100 90 100 {lab=Vref}
N 80 60 80 100 {lab=Vref}
N 80 60 420 60 {lab=Vref}
N 420 60 420 70 {lab=Vref}
N 720 70 720 80 {lab=Vref}
N 720 40 720 70 {lab=Vref}
N 420 70 720 70 {lab=Vref}
N 420 70 420 80 {lab=Vref}
N 720 140 720 170 {lab=net12}
N 720 170 720 320 {lab=net12}
N 80 170 720 170 {lab=net12}
N 80 120 80 170 {lab=net12}
N 80 120 90 120 {lab=net12}
C {n2s_iopin.sym} 720 40 0 0 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 50 40 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 90 80 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_npn.sym} 680 560 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_npn.sym} 380 320 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 410 80 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 710 80 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 710 320 0 0 {name=R3 disp=R3 value=""}
C {n2s_gnd.sym} 720 630 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 420 390 0 0 {name=n2s_g4 lab=VSS}
