v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 90 260 100 {lab=VDD}
N 520 90 520 100 {lab=VDD}
N 400 90 400 100 {lab=VDD}
N 520 460 520 470 {lab=VSS}
N 400 460 400 470 {lab=VSS}
N 520 390 520 400 {lab=net17}
N 520 340 520 350 {lab=net17}
N 520 310 530 310 {lab=net17}
N 180 250 180 260 {lab=net17}
N 130 220 140 220 {lab=Vint}
N 440 310 480 310 {lab=net18}
N 440 430 480 430 {lab=net23}
N 370 180 400 180 {lab=net7}
N 370 180 370 220 {lab=net7}
N 370 220 400 220 {lab=net7}
N 400 180 400 190 {lab=net7}
N 400 160 400 180 {lab=net7}
N 520 180 540 180 {lab=net8}
N 540 180 540 220 {lab=net8}
N 520 220 540 220 {lab=net8}
N 520 160 520 180 {lab=net8}
N 520 180 520 190 {lab=net8}
N 520 260 530 260 {lab=P2}
N 520 250 520 260 {lab=P2}
N 520 260 520 280 {lab=P2}
N 130 130 220 130 {lab=P1}
N 360 80 360 220 {lab=P3}
N 350 220 360 220 {lab=P3}
N 440 130 470 130 {lab=net4}
N 400 260 400 280 {lab=net4}
N 400 250 400 260 {lab=net4}
N 400 260 450 260 {lab=net4}
N 450 220 450 260 {lab=net4}
N 450 220 470 220 {lab=net4}
N 470 130 470 220 {lab=net4}
N 470 220 480 220 {lab=net4}
N 470 130 480 130 {lab=net4}
N 440 220 450 220 {lab=net4}
N 390 310 400 310 {lab=net16}
N 390 310 390 350 {lab=net16}
N 390 350 400 350 {lab=net16}
N 310 310 390 310 {lab=net16}
N 310 250 310 310 {lab=net16}
N 400 350 400 400 {lab=net16}
N 400 340 400 350 {lab=net16}
N 280 220 310 220 {lab=net10}
N 280 170 280 220 {lab=net10}
N 310 170 310 190 {lab=net10}
N 280 170 310 170 {lab=net10}
N 210 180 210 220 {lab=net10}
N 180 220 210 220 {lab=net10}
N 180 180 210 180 {lab=net10}
N 180 180 180 190 {lab=net10}
N 210 180 260 180 {lab=net10}
N 260 170 260 180 {lab=net10}
N 260 170 280 170 {lab=net10}
N 260 160 260 170 {lab=net10}
C {n2s_iopin.sym} 130 130 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 530 260 0 1 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 360 80 0 0 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 130 220 0 0 {name=n2s_p4 lab=Vint}
C {n2s_iopin.sym} 100 80 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 100 110 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 480 400 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_pmos4.sym} 480 190 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_pmos3.sym} 220 100 0 0 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_pmos4.sym} 440 190 0 1 {name=M4 disp=M4 model=pmos}
C {n2s_nmos4.sym} 440 280 0 1 {name=M5 disp=M5 model=nmos}
C {n2s_pmos3.sym} 480 100 0 0 {name=M10 disp=M10 model=pmos body=VDD}
C {n2s_pmos3.sym} 440 100 0 1 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_nmos4.sym} 480 280 0 0 {name=MA6 disp=MA6 model=nmos}
C {n2s_nmos3.sym} 440 400 0 1 {name=M7 disp=M7 model=nmos body=VSS}
C {n2s_pmos4.sym} 350 190 0 1 {name=M8 disp=M8 model=pmos}
C {n2s_pmos4.sym} 140 190 0 0 {name=M9 disp=M9 model=pmos}
C {n2s_gnd.sym} 520 470 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 260 90 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 520 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 400 90 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 400 470 0 0 {name=n2s_g11 lab=VSS}
C {n2s_lab_pin.sym} 520 390 0 0 {name=n2s_l12 lab=net17}
C {n2s_lab_pin.sym} 520 350 0 0 {name=n2s_l13 lab=net17}
C {n2s_lab_pin.sym} 530 310 0 0 {name=n2s_l14 lab=net17}
C {n2s_lab_pin.sym} 180 260 0 0 {name=n2s_l15 lab=net17}
