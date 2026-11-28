v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 100 280 110 {lab=VDD}
N 280 510 280 520 {lab=VSS}
N 280 330 280 340 {lab=Vont}
N 280 440 280 450 {lab=Vont}
N 180 330 180 340 {lab=Vont}
N 340 430 340 440 {lab=Vont}
N 70 400 80 400 {lab=net44}
N 70 360 70 400 {lab=net44}
N 70 360 120 360 {lab=net44}
N 120 360 120 370 {lab=net44}
N 70 220 80 220 {lab=net45}
N 70 180 70 220 {lab=net45}
N 70 180 120 180 {lab=net45}
N 120 180 120 190 {lab=net45}
N 280 300 360 300 {lab=Vont}
N 280 180 280 270 {lab=net38}
N 280 180 290 180 {lab=net38}
N 290 140 290 180 {lab=net38}
N 280 140 290 140 {lab=net38}
N 280 170 280 180 {lab=net38}
N 70 480 240 480 {lab=Vin}
N 180 260 180 270 {lab=net43}
N 130 260 180 260 {lab=net43}
N 180 140 180 260 {lab=net43}
N 180 140 240 140 {lab=net43}
N 130 220 130 260 {lab=net43}
N 120 220 130 220 {lab=net43}
N 120 260 130 260 {lab=net43}
N 120 250 120 260 {lab=net43}
N 140 400 230 400 {lab=net39}
N 230 360 230 400 {lab=net39}
N 120 400 140 400 {lab=net39}
N 140 400 140 440 {lab=net39}
N 120 440 140 440 {lab=net39}
N 120 430 120 440 {lab=net39}
N 340 360 340 370 {lab=net39}
N 230 360 340 360 {lab=net39}
N 230 300 230 360 {lab=net39}
N 230 300 240 300 {lab=net39}
C {n2s_iopin.sym} 70 480 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 360 300 0 1 {name=n2s_p2 lab=Vont}
C {n2s_iopin.sym} 40 100 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 40 130 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos4.sym} 240 270 0 0 {name=M2 disp=M2 model=nmos}
C {n2s_nmos3.sym} 240 450 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos4.sym} 240 110 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 80 370 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 80 190 0 0 {name=M5 disp=M5 model=nmos}
C {n2s_cap_v.sym} 170 270 0 0 {name=C2 disp=C2 value=""}
C {n2s_cap_v.sym} 330 370 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 280 520 0 0 {name=n2s_g5 lab=VSS}
C {n2s_vdd.sym} 280 100 0 0 {name=n2s_v6 lab=VDD}
C {n2s_lab_pin.sym} 280 340 0 0 {name=n2s_l7 lab=Vont}
C {n2s_lab_pin.sym} 280 440 0 0 {name=n2s_l8 lab=Vont}
C {n2s_lab_pin.sym} 180 340 0 0 {name=n2s_l9 lab=Vont}
C {n2s_lab_pin.sym} 340 440 0 0 {name=n2s_l10 lab=Vont}
