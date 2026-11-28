v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 450 60 760 60 {lab=VDD}
N 500 60 500 80 {lab=VDD}
N 500 80 500 110 {lab=VDD}
N 760 60 760 80 {lab=VDD}
N 760 80 760 110 {lab=VDD}
N 120 230 120 260 {lab=net20}
N 280 230 280 260 {lab=net20}
N 120 260 120 280 {lab=net20}
N 120 280 280 280 {lab=net20}
N 280 260 280 280 {lab=net20}
N 200 280 200 300 {lab=net20}
N 500 140 500 180 {lab=Yout}
N 500 180 500 210 {lab=Yout}
N 120 160 120 200 {lab=Yout}
N 120 160 500 160 {lab=Yout}
N 760 140 760 180 {lab=net5}
N 760 180 760 210 {lab=net5}
N 280 180 280 200 {lab=net5}
N 280 180 410 180 {lab=net5}
N 410 180 410 500 {lab=net5}
N 410 500 880 500 {lab=net5}
N 880 160 880 500 {lab=net5}
N 760 160 880 160 {lab=net5}
N 500 240 500 280 {lab=net17}
N 450 260 500 260 {lab=net17}
N 450 260 450 280 {lab=net17}
N 760 240 760 280 {lab=net16}
N 760 260 810 260 {lab=net16}
N 810 260 810 280 {lab=net16}
N 500 310 500 340 {lab=net33}
N 500 340 500 380 {lab=net33}
N 760 310 760 340 {lab=net32}
N 760 340 760 380 {lab=net32}
N 200 330 200 360 {lab=VSS}
N 200 360 200 380 {lab=VSS}
N 500 410 500 440 {lab=VSS}
N 500 440 500 460 {lab=VSS}
N 760 410 760 440 {lab=VSS}
N 760 440 760 460 {lab=VSS}
N 450 340 450 360 {lab=VSS}
N 810 340 810 360 {lab=VSS}
N 700 460 760 460 {lab=VSS}
N 40 230 80 230 {lab=Vin_1}
N 320 230 360 230 {lab=Vin_2}
N 40 330 160 330 {lab=P4}
N 540 110 650 110 {lab=P2}
N 650 110 720 110 {lab=P2}
N 540 210 650 210 {lab=Vbias2}
N 650 210 720 210 {lab=Vbias2}
N 540 310 650 310 {lab=P1}
N 650 310 720 310 {lab=P1}
N 540 410 650 410 {lab=P3}
N 650 410 720 410 {lab=P3}
C {n2s_iopin.sym} 450 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 700 460 0 0 {name=n2s_p2 lab=VSS}
C {n2s_ipin.sym} 40 230 0 0 {name=n2s_p3 lab=Vin_1}
C {n2s_ipin.sym} 360 230 0 1 {name=n2s_p4 lab=Vin_2}
C {n2s_ipin.sym} 40 330 0 0 {name=n2s_p5 lab=P4}
C {n2s_ipin.sym} 650 110 0 0 {name=n2s_p6 lab=P2}
C {n2s_ipin.sym} 650 210 0 0 {name=n2s_p7 lab=Vbias2}
C {n2s_ipin.sym} 650 310 0 0 {name=n2s_p8 lab=P1}
C {n2s_ipin.sym} 650 410 0 0 {name=n2s_p9 lab=P3}
C {n2s_nmos4.sym} 80 200 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 320 200 0 1 {name=M6 disp=M6 model=nmos}
C {n2s_nmos4.sym} 160 300 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_pmos4.sym} 540 80 0 1 {name=M5 disp=M5 model=pmos}
C {n2s_pmos4.sym} 540 180 0 1 {name=MVout disp=MVout model=pmos}
C {n2s_nmos4.sym} 540 280 0 1 {name=MA disp=MA model=nmos}
C {n2s_nmos4.sym} 540 380 0 1 {name=M4 disp=M4 model=nmos}
C {n2s_pmos4.sym} 720 80 0 0 {name=Mg disp=Mg model=pmos}
C {n2s_pmos4.sym} 720 180 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 720 280 0 0 {name=Ms disp=Ms model=nmos}
C {n2s_nmos4.sym} 720 380 0 0 {name=M2 disp=M2 model=nmos}
C {n2s_cap_v.sym} 440 280 0 0 {name=C_2 disp=C_2 value=""}
C {n2s_cap_v.sym} 800 280 0 0 {name=C_1 disp=C_1 value=""}
C {n2s_vdd.sym} 630 60 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 200 380 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 500 460 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 760 460 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 450 360 0 0 {name=n2s_g14 lab=VSS}
C {n2s_gnd.sym} 810 360 0 0 {name=n2s_g15 lab=VSS}
