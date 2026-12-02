v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 20 840 20 {lab=VDD}
N 280 20 280 50 {lab=VDD}
N 280 50 280 70 {lab=VDD}
N 280 50 300 50 {lab=VDD}
N 300 50 300 100 {lab=VDD}
N 280 100 300 100 {lab=VDD}
N 580 20 580 50 {lab=VDD}
N 580 50 580 70 {lab=VDD}
N 560 50 580 50 {lab=VDD}
N 560 50 560 100 {lab=VDD}
N 560 100 580 100 {lab=VDD}
N 800 20 800 50 {lab=VDD}
N 800 50 800 70 {lab=VDD}
N 800 50 820 50 {lab=VDD}
N 820 50 820 100 {lab=VDD}
N 800 100 820 100 {lab=VDD}
N 80 100 240 100 {lab=Vb1}
N 620 100 690 100 {lab=Vb3}
N 690 100 760 100 {lab=Vb3}
N 690 60 690 100 {lab=Vb3}
N 280 130 280 170 {lab=net8}
N 160 170 280 170 {lab=net8}
N 280 170 400 170 {lab=net8}
N 160 170 160 190 {lab=net8}
N 160 190 160 210 {lab=net8}
N 160 190 180 190 {lab=net8}
N 180 190 180 240 {lab=net8}
N 160 240 180 240 {lab=net8}
N 400 170 400 190 {lab=net8}
N 400 190 400 210 {lab=net8}
N 380 190 400 190 {lab=net8}
N 380 190 380 240 {lab=net8}
N 380 240 400 240 {lab=net8}
N 80 240 120 240 {lab=VIN}
N 440 240 490 240 {lab=VN}
N 580 130 580 180 {lab=net9}
N 580 180 580 200 {lab=net9}
N 560 180 580 180 {lab=net9}
N 560 180 560 230 {lab=net9}
N 560 230 580 230 {lab=net9}
N 800 130 800 180 {lab=net10}
N 800 180 800 200 {lab=net10}
N 800 180 820 180 {lab=net10}
N 820 180 820 230 {lab=net10}
N 800 230 820 230 {lab=net10}
N 620 230 690 230 {lab=Vb4}
N 690 230 760 230 {lab=Vb4}
N 690 190 690 230 {lab=Vb4}
N 580 260 580 290 {lab=V01}
N 580 290 580 330 {lab=V01}
N 580 290 710 290 {lab=V01}
N 800 260 800 290 {lab=Vo2}
N 800 290 800 330 {lab=Vo2}
N 800 290 900 290 {lab=Vo2}
N 620 360 690 360 {lab=Vb5}
N 690 360 760 360 {lab=Vb5}
N 690 320 690 360 {lab=Vb5}
N 160 270 160 450 {lab=net19}
N 160 450 580 450 {lab=net19}
N 580 390 580 410 {lab=net19}
N 580 410 580 450 {lab=net19}
N 580 450 580 490 {lab=net19}
N 560 360 580 360 {lab=net19}
N 560 360 560 410 {lab=net19}
N 560 410 580 410 {lab=net19}
N 400 270 400 430 {lab=VB2}
N 400 430 800 430 {lab=VB2}
N 800 390 800 410 {lab=VB2}
N 800 410 800 430 {lab=VB2}
N 800 430 800 490 {lab=VB2}
N 800 360 820 360 {lab=VB2}
N 820 360 820 410 {lab=VB2}
N 800 410 820 410 {lab=VB2}
N 620 520 690 520 {lab=BIAS2}
N 690 520 760 520 {lab=BIAS2}
N 690 480 690 520 {lab=BIAS2}
N 580 550 580 570 {lab=VSS}
N 580 570 580 600 {lab=VSS}
N 560 520 580 520 {lab=VSS}
N 560 520 560 570 {lab=VSS}
N 560 570 580 570 {lab=VSS}
N 800 550 800 570 {lab=VSS}
N 800 570 800 600 {lab=VSS}
N 800 520 820 520 {lab=VSS}
N 820 520 820 570 {lab=VSS}
N 800 570 820 570 {lab=VSS}
N 580 600 850 600 {lab=VSS}
C {n2s_iopin.sym} 230 20 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 850 600 0 1 {name=n2s_p2 lab=VSS}
C {n2s_ipin.sym} 80 240 0 0 {name=n2s_p3 lab=VIN}
C {n2s_ipin.sym} 690 480 0 0 {name=n2s_p4 lab=BIAS2}
C {n2s_opin.sym} 710 290 0 1 {name=n2s_p5 lab=V01}
C {n2s_ipin.sym} 490 240 0 1 {name=n2s_p6 lab=VN}
C {n2s_ipin.sym} 80 100 0 0 {name=n2s_p7 lab=Vb1}
C {n2s_ipin.sym} 690 60 0 0 {name=n2s_p8 lab=Vb3}
C {n2s_ipin.sym} 690 190 0 0 {name=n2s_p9 lab=Vb4}
C {n2s_ipin.sym} 690 320 0 0 {name=n2s_p10 lab=Vb5}
C {n2s_opin.sym} 900 290 0 1 {name=n2s_p11 lab=Vo2}
C {n2s_pmos4.sym} 240 70 0 0 {name=Mp3 disp=Mp3 model=pmos}
C {n2s_pmos4.sym} 620 70 0 1 {name=Mp4 disp=Mp4 model=pmos}
C {n2s_pmos4.sym} 760 70 0 0 {name=Mps disp=Mps model=pmos}
C {n2s_pmos4.sym} 120 210 0 0 {name=Mp1 disp=Mp1 model=pmos}
C {n2s_pmos4.sym} 440 210 0 1 {name=Mpi disp=Mpi model=pmos}
C {n2s_pmos4.sym} 620 200 0 1 {name=Mp6 disp=Mp6 model=pmos}
C {n2s_pmos4.sym} 760 200 0 0 {name=Mp7 disp=Mp7 model=pmos}
C {n2s_nmos4.sym} 620 330 0 1 {name=Mn1 disp=Mn1 model=nmos}
C {n2s_nmos4.sym} 760 330 0 0 {name=Mn2 disp=Mn2 model=nmos}
C {n2s_nmos4.sym} 620 490 0 1 {name=Mn3 disp=Mn3 model=nmos}
C {n2s_nmos4.sym} 760 490 0 0 {name=Mn4 disp=Mn4 model=nmos}
C {n2s_vdd.sym} 840 20 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 690 600 0 0 {name=n2s_g13 lab=VSS}
