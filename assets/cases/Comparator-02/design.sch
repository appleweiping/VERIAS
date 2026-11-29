v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 380 90 380 100 {lab=VDD}
N 680 90 680 100 {lab=VDD}
N 160 90 160 100 {lab=VDD}
N 520 90 520 100 {lab=VDD}
N 380 520 380 530 {lab=VSS}
N 680 280 680 290 {lab=VSS}
N 160 280 160 290 {lab=VSS}
N 720 130 730 130 {lab=CLK_1}
N 110 130 120 130 {lab=CLK_2}
N 330 490 330 540 {lab=CLK_3}
N 330 490 340 490 {lab=CLK_3}
N 110 370 220 370 {lab=Inn}
N 630 370 730 370 {lab=Inp}
N 260 290 260 340 {lab=net44}
N 260 290 370 290 {lab=net44}
N 370 250 380 250 {lab=net44}
N 370 250 370 290 {lab=net44}
N 380 280 380 290 {lab=net44}
N 370 290 380 290 {lab=net44}
N 520 290 530 290 {lab=net48}
N 520 280 520 290 {lab=net48}
N 530 250 530 290 {lab=net48}
N 520 250 530 250 {lab=net48}
N 530 290 590 290 {lab=net48}
N 590 290 590 340 {lab=net48}
N 380 210 380 220 {lab=net42}
N 460 250 480 250 {lab=net42}
N 460 200 460 250 {lab=net42}
N 160 210 160 220 {lab=net42}
N 470 130 480 130 {lab=net42}
N 470 130 470 200 {lab=net42}
N 460 200 470 200 {lab=net42}
N 380 160 380 200 {lab=net42}
N 160 160 160 210 {lab=net42}
N 380 200 380 210 {lab=net42}
N 380 200 460 200 {lab=net42}
N 160 210 380 210 {lab=net42}
N 430 210 520 210 {lab=net43}
N 520 200 520 210 {lab=net43}
N 520 210 520 220 {lab=net43}
N 430 130 430 210 {lab=net43}
N 420 130 430 130 {lab=net43}
N 430 210 430 250 {lab=net43}
N 420 250 430 250 {lab=net43}
N 520 160 520 200 {lab=net43}
N 520 200 680 200 {lab=net43}
N 680 200 680 220 {lab=net43}
N 680 160 680 200 {lab=net43}
N 260 400 260 410 {lab=net39}
N 260 370 270 370 {lab=net39}
N 270 370 270 410 {lab=net39}
N 260 410 270 410 {lab=net39}
N 590 410 590 420 {lab=net39}
N 380 420 590 420 {lab=net39}
N 380 420 380 430 {lab=net39}
N 580 410 590 410 {lab=net39}
N 580 370 580 410 {lab=net39}
N 580 370 590 370 {lab=net39}
N 590 400 590 410 {lab=net39}
N 380 430 380 460 {lab=net39}
N 260 430 380 430 {lab=net39}
N 260 410 260 430 {lab=net39}
C {n2s_iopin.sym} 730 130 0 1 {name=n2s_p1 lab=CLK_1}
C {n2s_iopin.sym} 110 130 0 0 {name=n2s_p2 lab=CLK_2}
C {n2s_iopin.sym} 330 540 0 0 {name=n2s_p3 lab=CLK_3}
C {n2s_iopin.sym} 110 370 0 0 {name=n2s_p4 lab=Inn}
C {n2s_iopin.sym} 730 370 0 1 {name=n2s_p5 lab=Inp}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p6 lab=VDD}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p7 lab=VSS}
C {n2s_nmos3.sym} 340 460 0 0 {name=Mui1 disp=Mui1 model=nmos body=VSS}
C {n2s_nmos4.sym} 420 220 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 220 340 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 480 220 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_pmos3.sym} 420 100 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_nmos4.sym} 630 340 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos3.sym} 720 100 0 1 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_cap_v.sym} 670 220 0 0 {name=CL_1 disp=CL_1 value=""}
C {n2s_cap_v.sym} 150 280 2 1 {name=CL_2 disp=CL_2 value=""}
C {n2s_pmos3.sym} 120 100 0 0 {name=M5 disp=M5 model=pmos body=VDD}
C {n2s_pmos3.sym} 480 100 0 0 {name=M8 disp=M8 model=pmos body=VDD}
C {n2s_gnd.sym} 380 530 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 380 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 680 90 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 680 290 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 160 290 0 0 {name=n2s_g12 lab=VSS}
C {n2s_vdd.sym} 160 90 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 520 90 0 0 {name=n2s_v14 lab=VDD}
