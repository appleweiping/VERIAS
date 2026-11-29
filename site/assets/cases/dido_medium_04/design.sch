v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 570 110 570 120 {lab=VDD}
N 440 110 440 120 {lab=VDD}
N 260 110 260 120 {lab=VDD}
N 440 500 440 510 {lab=VSS}
N 570 500 570 510 {lab=VSS}
N 130 250 140 250 {lab=VN}
N 570 210 600 210 {lab=net10}
N 600 210 600 250 {lab=net10}
N 570 250 600 250 {lab=net10}
N 570 180 570 210 {lab=net10}
N 570 210 570 220 {lab=net10}
N 410 210 440 210 {lab=net9}
N 410 210 410 250 {lab=net9}
N 410 250 440 250 {lab=net9}
N 440 210 440 220 {lab=net9}
N 440 180 440 210 {lab=net9}
N 570 290 580 290 {lab=Vo2}
N 570 280 570 290 {lab=Vo2}
N 570 290 570 340 {lab=Vo2}
N 480 150 520 150 {lab=Vb3}
N 520 100 520 150 {lab=Vb3}
N 520 150 530 150 {lab=Vb3}
N 500 470 530 470 {lab=BIAS2}
N 500 470 500 540 {lab=BIAS2}
N 480 470 500 470 {lab=BIAS2}
N 130 150 220 150 {lab=Vb1}
N 520 190 520 250 {lab=Vb4}
N 520 190 580 190 {lab=Vb4}
N 480 250 520 250 {lab=Vb4}
N 520 250 530 250 {lab=Vb4}
N 520 320 580 320 {lab=Vb5}
N 520 320 520 370 {lab=Vb5}
N 520 370 530 370 {lab=Vb5}
N 480 370 520 370 {lab=Vb5}
N 360 100 360 250 {lab=VIN}
N 350 250 360 250 {lab=VIN}
N 440 290 440 340 {lab=V01}
N 420 100 420 120 {lab=V01}
N 390 120 420 120 {lab=V01}
N 390 120 390 290 {lab=V01}
N 390 290 440 290 {lab=V01}
N 440 280 440 290 {lab=V01}
N 430 370 440 370 {lab=net19}
N 430 370 430 410 {lab=net19}
N 430 410 440 410 {lab=net19}
N 310 370 430 370 {lab=net19}
N 310 280 310 370 {lab=net19}
N 440 410 440 440 {lab=net19}
N 440 400 440 410 {lab=net19}
N 280 250 310 250 {lab=net8}
N 280 210 280 250 {lab=net8}
N 260 210 280 210 {lab=net8}
N 260 200 260 210 {lab=net8}
N 280 210 310 210 {lab=net8}
N 310 210 310 220 {lab=net8}
N 180 200 180 220 {lab=net8}
N 180 200 210 200 {lab=net8}
N 180 250 210 250 {lab=net8}
N 210 200 210 250 {lab=net8}
N 260 180 260 200 {lab=net8}
N 210 200 260 200 {lab=net8}
N 570 430 570 440 {lab=VB2}
N 570 410 570 430 {lab=VB2}
N 570 410 580 410 {lab=VB2}
N 580 370 580 410 {lab=VB2}
N 570 370 580 370 {lab=VB2}
N 570 400 570 410 {lab=VB2}
N 180 280 180 430 {lab=VB2}
N 180 430 570 430 {lab=VB2}
C {n2s_iopin.sym} 500 540 0 0 {name=n2s_p1 lab=BIAS2}
C {n2s_iopin.sym} 420 100 0 0 {name=n2s_p2 lab=V01}
C {n2s_iopin.sym} 360 100 0 0 {name=n2s_p3 lab=VIN}
C {n2s_iopin.sym} 130 250 0 0 {name=n2s_p4 lab=VN}
C {n2s_iopin.sym} 130 150 0 0 {name=n2s_p5 lab=Vb1}
C {n2s_iopin.sym} 520 100 0 0 {name=n2s_p6 lab=Vb3}
C {n2s_iopin.sym} 580 190 0 1 {name=n2s_p7 lab=Vb4}
C {n2s_iopin.sym} 580 320 0 1 {name=n2s_p8 lab=Vb5}
C {n2s_iopin.sym} 580 290 0 1 {name=n2s_p9 lab=Vo2}
C {n2s_iopin.sym} 100 100 0 0 {name=n2s_p10 lab=VDD}
C {n2s_iopin.sym} 100 130 0 0 {name=n2s_p11 lab=VSS}
C {n2s_pmos3.sym} 530 120 0 0 {name=Mps disp=Mps model=pmos body=VDD}
C {n2s_nmos3.sym} 480 440 0 1 {name=Mn3 disp=Mn3 model=nmos body=VSS}
C {n2s_pmos3.sym} 480 120 0 1 {name=Mp4 disp=Mp4 model=pmos body=VDD}
C {n2s_pmos4.sym} 530 220 0 0 {name=Mp7 disp=Mp7 model=pmos}
C {n2s_pmos4.sym} 480 220 0 1 {name=Mp6 disp=Mp6 model=pmos}
C {n2s_nmos4.sym} 530 340 0 0 {name=Mn2 disp=Mn2 model=nmos}
C {n2s_pmos4.sym} 140 220 0 0 {name=Mpi disp=Mpi model=pmos}
C {n2s_pmos3.sym} 220 120 0 0 {name=Mp3 disp=Mp3 model=pmos body=VDD}
C {n2s_nmos3.sym} 530 440 0 0 {name=Mn4 disp=Mn4 model=nmos body=VSS}
C {n2s_nmos4.sym} 480 340 0 1 {name=Mn1 disp=Mn1 model=nmos}
C {n2s_pmos4.sym} 350 220 0 1 {name=Mp1 disp=Mp1 model=pmos}
C {n2s_vdd.sym} 570 110 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 440 510 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 440 110 0 0 {name=n2s_v14 lab=VDD}
C {n2s_vdd.sym} 260 110 0 0 {name=n2s_v15 lab=VDD}
C {n2s_gnd.sym} 570 510 0 0 {name=n2s_g16 lab=VSS}
