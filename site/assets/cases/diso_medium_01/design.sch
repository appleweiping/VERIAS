v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 140 60 700 60 {lab=VDD}
N 200 60 200 80 {lab=VDD}
N 500 60 500 80 {lab=VDD}
N 700 60 700 80 {lab=VDD}
N 200 80 200 110 {lab=VDD}
N 500 80 500 110 {lab=VDD}
N 700 80 700 110 {lab=VDD}
N 200 140 200 160 {lab=net10}
N 120 160 120 180 {lab=net10}
N 120 160 280 160 {lab=net10}
N 280 160 280 180 {lab=net10}
N 120 180 120 210 {lab=net10}
N 280 180 280 210 {lab=net10}
N 500 140 500 180 {lab=net7}
N 500 180 500 210 {lab=net7}
N 700 140 700 180 {lab=net8}
N 700 180 700 210 {lab=net8}
N 500 240 500 280 {lab=net4}
N 540 110 660 110 {lab=net4}
N 540 210 660 210 {lab=net4}
N 600 110 600 210 {lab=net4}
N 540 210 540 260 {lab=net4}
N 500 260 540 260 {lab=net4}
N 540 310 660 310 {lab=net18}
N 540 410 660 410 {lab=net23}
N 500 340 500 380 {lab=net16}
N 500 310 500 340 {lab=net16}
N 280 240 280 360 {lab=net16}
N 280 360 500 360 {lab=net16}
N 700 340 700 380 {lab=net17}
N 700 310 700 340 {lab=net17}
N 120 240 120 500 {lab=net17}
N 120 500 760 500 {lab=net17}
N 760 360 760 500 {lab=net17}
N 700 360 760 360 {lab=net17}
N 500 410 500 440 {lab=VSS}
N 500 440 500 460 {lab=VSS}
N 700 410 700 440 {lab=VSS}
N 700 440 700 460 {lab=VSS}
N 650 460 700 460 {lab=VSS}
N 700 240 700 280 {lab=P2}
N 700 260 790 260 {lab=P2}
N 40 110 160 110 {lab=P1}
N 40 210 80 210 {lab=Vint}
N 320 210 360 210 {lab=P3}
C {n2s_iopin.sym} 140 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 650 460 0 0 {name=n2s_p2 lab=VSS}
C {n2s_opin.sym} 790 260 0 1 {name=n2s_p3 lab=P2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p4 lab=P1}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p5 lab=Vint}
C {n2s_ipin.sym} 360 210 0 1 {name=n2s_p6 lab=P3}
C {n2s_pmos4.sym} 160 80 0 0 {name=M3 disp=M3 model=pmos}
C {n2s_pmos4.sym} 80 180 0 0 {name=M9 disp=M9 model=pmos}
C {n2s_pmos4.sym} 320 180 0 1 {name=M8 disp=M8 model=pmos}
C {n2s_pmos4.sym} 540 80 0 1 {name=M6 disp=M6 model=pmos}
C {n2s_pmos4.sym} 540 180 0 1 {name=M4 disp=M4 model=pmos}
C {n2s_nmos4.sym} 540 280 0 1 {name=M5 disp=M5 model=nmos}
C {n2s_nmos4.sym} 540 380 0 1 {name=M7 disp=M7 model=nmos}
C {n2s_pmos4.sym} 660 80 0 0 {name=M10 disp=M10 model=pmos}
C {n2s_pmos4.sym} 660 180 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_nmos4.sym} 660 280 0 0 {name=MA6 disp=MA6 model=nmos}
C {n2s_nmos4.sym} 660 380 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_vdd.sym} 440 60 0 0 {name=n2s_v7 lab=VDD}
C {n2s_gnd.sym} 500 460 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 700 460 0 0 {name=n2s_g9 lab=VSS}
