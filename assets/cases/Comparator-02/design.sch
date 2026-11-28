v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 80 390 90 {lab=VDD}
N 680 80 680 90 {lab=VDD}
N 210 80 210 90 {lab=VDD}
N 550 80 550 90 {lab=VDD}
N 390 450 390 460 {lab=VSS}
N 680 270 680 280 {lab=VSS}
N 210 270 210 280 {lab=VSS}
N 390 200 390 210 {lab=net42}
N 500 240 510 240 {lab=net42}
N 390 150 390 160 {lab=net42}
N 210 200 210 210 {lab=net42}
N 210 150 210 160 {lab=net42}
N 500 120 510 120 {lab=net42}
N 720 120 730 120 {lab=CLK_1}
N 160 120 170 120 {lab=CLK_2}
N 340 420 340 470 {lab=CLK_3}
N 340 420 350 420 {lab=CLK_3}
N 160 320 270 320 {lab=Inn}
N 630 320 730 320 {lab=Inp}
N 310 280 310 290 {lab=net44}
N 310 280 380 280 {lab=net44}
N 380 240 390 240 {lab=net44}
N 380 240 380 280 {lab=net44}
N 390 270 390 280 {lab=net44}
N 380 280 390 280 {lab=net44}
N 550 280 560 280 {lab=net48}
N 550 270 550 280 {lab=net48}
N 560 240 560 280 {lab=net48}
N 550 240 560 240 {lab=net48}
N 560 280 590 280 {lab=net48}
N 590 280 590 290 {lab=net48}
N 550 200 680 200 {lab=net43}
N 550 190 550 200 {lab=net43}
N 550 200 550 210 {lab=net43}
N 450 120 450 190 {lab=net43}
N 430 120 450 120 {lab=net43}
N 450 190 550 190 {lab=net43}
N 450 190 450 240 {lab=net43}
N 430 240 450 240 {lab=net43}
N 680 200 680 210 {lab=net43}
N 680 150 680 200 {lab=net43}
N 550 150 550 190 {lab=net43}
N 310 350 310 360 {lab=net39}
N 310 320 320 320 {lab=net39}
N 320 320 320 360 {lab=net39}
N 310 360 320 360 {lab=net39}
N 590 360 590 370 {lab=net39}
N 390 370 590 370 {lab=net39}
N 390 370 390 380 {lab=net39}
N 580 360 590 360 {lab=net39}
N 580 320 580 360 {lab=net39}
N 580 320 590 320 {lab=net39}
N 590 350 590 360 {lab=net39}
N 390 380 390 390 {lab=net39}
N 310 380 390 380 {lab=net39}
N 310 360 310 380 {lab=net39}
C {n2s_iopin.sym} 730 120 0 1 {name=n2s_p1 lab=CLK_1}
C {n2s_iopin.sym} 160 120 0 0 {name=n2s_p2 lab=CLK_2}
C {n2s_iopin.sym} 340 470 0 0 {name=n2s_p3 lab=CLK_3}
C {n2s_iopin.sym} 160 320 0 0 {name=n2s_p4 lab=Inn}
C {n2s_iopin.sym} 730 320 0 1 {name=n2s_p5 lab=Inp}
C {n2s_iopin.sym} 90 80 0 0 {name=n2s_p6 lab=VDD}
C {n2s_iopin.sym} 90 110 0 0 {name=n2s_p7 lab=VSS}
C {n2s_nmos3.sym} 350 390 0 0 {name=Mui1 disp=Mui1 model=nmos body=VSS}
C {n2s_nmos4.sym} 430 210 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 270 290 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 510 210 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_pmos3.sym} 430 90 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_nmos4.sym} 630 290 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos3.sym} 720 90 0 1 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_cap_v.sym} 670 210 0 0 {name=CL_1 disp=CL_1 value=""}
C {n2s_cap_v.sym} 200 270 2 1 {name=CL_2 disp=CL_2 value=""}
C {n2s_pmos3.sym} 170 90 0 0 {name=M5 disp=M5 model=pmos body=VDD}
C {n2s_pmos3.sym} 510 90 0 0 {name=M8 disp=M8 model=pmos body=VDD}
C {n2s_gnd.sym} 390 460 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 390 80 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 680 80 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 680 280 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 210 280 0 0 {name=n2s_g12 lab=VSS}
C {n2s_vdd.sym} 210 80 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 550 80 0 0 {name=n2s_v14 lab=VDD}
C {n2s_lab_pin.sym} 390 200 0 0 {name=n2s_l15 lab=net42}
C {n2s_lab_pin.sym} 500 240 0 1 {name=n2s_l16 lab=net42}
C {n2s_lab_pin.sym} 390 160 0 0 {name=n2s_l17 lab=net42}
C {n2s_lab_pin.sym} 210 200 0 0 {name=n2s_l18 lab=net42}
C {n2s_lab_pin.sym} 210 160 0 0 {name=n2s_l19 lab=net42}
C {n2s_lab_pin.sym} 500 120 0 1 {name=n2s_l20 lab=net42}
