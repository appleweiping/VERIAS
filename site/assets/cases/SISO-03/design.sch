v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 190 230 190 240 {lab=vdd}
N 650 230 650 240 {lab=vdd}
N 470 230 470 240 {lab=vdd}
N 300 230 300 240 {lab=vdd}
N 600 350 610 350 {lab=net83}
N 570 350 580 350 {lab=net83}
N 580 310 580 350 {lab=net83}
N 530 310 580 310 {lab=net83}
N 580 350 600 350 {lab=net83}
N 600 270 610 270 {lab=net83}
N 600 270 600 350 {lab=net83}
N 470 310 470 320 {lab=net83}
N 530 310 530 320 {lab=net83}
N 470 310 530 310 {lab=net83}
N 470 300 470 310 {lab=net83}
N 350 310 350 320 {lab=net88}
N 420 350 430 350 {lab=net88}
N 400 350 420 350 {lab=net88}
N 420 270 420 350 {lab=net88}
N 420 270 430 270 {lab=net88}
N 300 300 300 310 {lab=net88}
N 300 310 300 320 {lab=net88}
N 300 310 350 310 {lab=net88}
N 390 350 400 350 {lab=net88}
N 400 310 400 350 {lab=net88}
N 350 310 400 310 {lab=net88}
N 250 350 260 350 {lab=net85}
N 250 310 250 350 {lab=net85}
N 250 270 260 270 {lab=net85}
N 190 300 190 310 {lab=net85}
N 190 310 250 310 {lab=net85}
N 240 270 250 270 {lab=net85}
N 240 170 240 270 {lab=net85}
N 240 170 440 170 {lab=net85}
N 250 270 250 310 {lab=net85}
N 710 310 710 320 {lab=vout1}
N 710 310 760 310 {lab=vout1}
N 760 310 790 310 {lab=vout1}
N 760 310 760 350 {lab=vout1}
N 750 350 760 350 {lab=vout1}
N 790 310 790 320 {lab=vout1}
N 650 310 680 310 {lab=vout1}
N 650 310 650 320 {lab=vout1}
N 650 300 650 310 {lab=vout1}
N 680 310 710 310 {lab=vout1}
N 680 170 680 310 {lab=vout1}
N 500 170 680 170 {lab=vout1}
N 790 300 790 310 {lab=vout1}
N 790 300 810 300 {lab=vout1}
N 710 380 710 390 {lab=vout2}
N 300 390 300 410 {lab=vout2}
N 320 390 340 390 {lab=vout2}
N 300 390 320 390 {lab=vout2}
N 320 350 320 390 {lab=vout2}
N 300 350 320 350 {lab=vout2}
N 350 380 350 390 {lab=vout2}
N 340 350 350 350 {lab=vout2}
N 340 350 340 390 {lab=vout2}
N 340 390 350 390 {lab=vout2}
N 530 390 530 400 {lab=vout2}
N 530 400 650 400 {lab=vout2}
N 650 390 650 400 {lab=vout2}
N 520 390 530 390 {lab=vout2}
N 530 380 530 390 {lab=vout2}
N 650 350 660 350 {lab=vout2}
N 660 350 660 390 {lab=vout2}
N 650 380 650 390 {lab=vout2}
N 650 390 660 390 {lab=vout2}
N 660 390 690 390 {lab=vout2}
N 300 380 300 390 {lab=vout2}
N 470 390 490 390 {lab=vout2}
N 470 380 470 390 {lab=vout2}
N 470 390 470 400 {lab=vout2}
N 350 400 470 400 {lab=vout2}
N 350 390 350 400 {lab=vout2}
N 520 350 530 350 {lab=vout2}
N 520 350 520 390 {lab=vout2}
N 490 390 520 390 {lab=vout2}
N 490 350 490 390 {lab=vout2}
N 470 350 490 350 {lab=vout2}
N 690 350 690 390 {lab=vout2}
N 690 350 710 350 {lab=vout2}
N 690 390 710 390 {lab=vout2}
N 790 380 790 400 {lab=vout2}
N 710 400 790 400 {lab=vout2}
N 710 390 710 400 {lab=vout2}
C {n2s_iopin.sym} 810 300 0 1 {name=n2s_p1 lab=vout1}
C {n2s_iopin.sym} 300 410 0 0 {name=n2s_p2 lab=vout2}
C {n2s_iopin.sym} 140 160 0 0 {name=n2s_p3 lab=vdd}
C {n2s_nmos4.sym} 570 320 0 1 {name=M4 disp=M4 model=nmos}
C {n2s_isrc.sym} 170 240 0 0 {name=Iin disp=Iin value=""}
C {n2s_pmos3.sym} 610 240 0 0 {name=M5 disp=M5 model=pmos body=vdd}
C {n2s_nmos4.sym} 390 320 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_pmos3.sym} 430 240 0 0 {name=M6 disp=M6 model=pmos body=vdd}
C {n2s_nmos4.sym} 260 320 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 430 320 0 0 {name=M7 disp=M7 model=nmos}
C {n2s_nmos4.sym} 610 320 0 0 {name=M8 disp=M8 model=nmos}
C {n2s_pmos3.sym} 260 240 0 0 {name=M2 disp=M2 model=pmos body=vdd}
C {n2s_nmos4.sym} 750 320 0 1 {name=M9 disp=M9 model=nmos}
C {n2s_cap_v.sym} 780 320 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_h.sym} 440 160 0 0 {name=RF disp=RF value=""}
C {n2s_vdd.sym} 190 230 0 0 {name=n2s_v4 lab=vdd}
C {n2s_vdd.sym} 650 230 0 0 {name=n2s_v5 lab=vdd}
C {n2s_vdd.sym} 470 230 0 0 {name=n2s_v6 lab=vdd}
C {n2s_vdd.sym} 300 230 0 0 {name=n2s_v7 lab=vdd}
