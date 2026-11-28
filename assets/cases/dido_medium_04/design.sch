v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 340 640 350 {lab=VB2}
N 640 310 650 310 {lab=VB2}
N 190 250 190 260 {lab=VB2}
N 640 390 640 400 {lab=VB2}
N 640 80 640 90 {lab=VDD}
N 440 80 440 90 {lab=VDD}
N 270 80 270 90 {lab=VDD}
N 440 460 440 470 {lab=VSS}
N 640 460 640 470 {lab=VSS}
N 590 220 600 220 {lab=Vb4}
N 480 220 490 220 {lab=Vb4}
N 590 310 600 310 {lab=Vb5}
N 480 310 490 310 {lab=Vb5}
N 140 220 150 220 {lab=VN}
N 640 180 640 190 {lab=net10}
N 640 220 670 220 {lab=net10}
N 670 180 670 220 {lab=net10}
N 640 180 670 180 {lab=net10}
N 640 150 640 180 {lab=net10}
N 410 220 440 220 {lab=net9}
N 410 180 410 220 {lab=net9}
N 410 180 440 180 {lab=net9}
N 440 150 440 180 {lab=net9}
N 440 180 440 190 {lab=net9}
N 640 260 640 280 {lab=Vo2}
N 640 260 650 260 {lab=Vo2}
N 640 250 640 260 {lab=Vo2}
N 480 120 580 120 {lab=Vb3}
N 580 120 600 120 {lab=Vb3}
N 580 70 580 120 {lab=Vb3}
N 500 430 600 430 {lab=BIAS2}
N 500 430 500 500 {lab=BIAS2}
N 480 430 500 430 {lab=BIAS2}
N 140 120 230 120 {lab=Vb1}
N 360 70 360 220 {lab=VIN}
N 350 220 360 220 {lab=VIN}
N 440 250 440 260 {lab=V01}
N 420 70 420 90 {lab=V01}
N 390 90 420 90 {lab=V01}
N 390 90 390 260 {lab=V01}
N 390 260 440 260 {lab=V01}
N 440 260 440 280 {lab=V01}
N 430 310 430 350 {lab=net19}
N 430 350 440 350 {lab=net19}
N 430 310 440 310 {lab=net19}
N 310 310 430 310 {lab=net19}
N 310 250 310 310 {lab=net19}
N 440 350 440 400 {lab=net19}
N 440 340 440 350 {lab=net19}
N 270 150 270 160 {lab=net8}
N 190 160 270 160 {lab=net8}
N 190 160 190 180 {lab=net8}
N 270 160 270 170 {lab=net8}
N 270 170 310 170 {lab=net8}
N 310 170 310 180 {lab=net8}
N 310 180 310 190 {lab=net8}
N 280 180 310 180 {lab=net8}
N 280 180 280 220 {lab=net8}
N 280 220 310 220 {lab=net8}
N 190 220 220 220 {lab=net8}
N 220 180 220 220 {lab=net8}
N 190 180 220 180 {lab=net8}
N 190 180 190 190 {lab=net8}
C {n2s_iopin.sym} 500 500 0 0 {name=n2s_p1 lab=BIAS2}
C {n2s_iopin.sym} 420 70 0 0 {name=n2s_p2 lab=V01}
C {n2s_iopin.sym} 360 70 0 0 {name=n2s_p3 lab=VIN}
C {n2s_iopin.sym} 140 220 0 0 {name=n2s_p4 lab=VN}
C {n2s_iopin.sym} 140 120 0 0 {name=n2s_p5 lab=Vb1}
C {n2s_iopin.sym} 580 70 0 0 {name=n2s_p6 lab=Vb3}
C {n2s_iopin.sym} 650 260 0 1 {name=n2s_p7 lab=Vo2}
C {n2s_iopin.sym} 590 220 0 0 {name=n2s_p8 lab=Vb4}
C {n2s_iopin.sym} 590 310 0 0 {name=n2s_p9 lab=Vb5}
C {n2s_iopin.sym} 110 70 0 0 {name=n2s_p10 lab=VDD}
C {n2s_iopin.sym} 110 100 0 0 {name=n2s_p11 lab=VSS}
C {n2s_pmos3.sym} 600 90 0 0 {name=Mps disp=Mps model=pmos body=VDD}
C {n2s_nmos3.sym} 480 400 0 1 {name=Mn3 disp=Mn3 model=nmos body=VSS}
C {n2s_pmos3.sym} 480 90 0 1 {name=Mp4 disp=Mp4 model=pmos body=VDD}
C {n2s_pmos4.sym} 600 190 0 0 {name=Mp7 disp=Mp7 model=pmos}
C {n2s_pmos4.sym} 480 190 0 1 {name=Mp6 disp=Mp6 model=pmos}
C {n2s_nmos4.sym} 600 280 0 0 {name=Mn2 disp=Mn2 model=nmos}
C {n2s_pmos4.sym} 150 190 0 0 {name=Mpi disp=Mpi model=pmos}
C {n2s_pmos3.sym} 230 90 0 0 {name=Mp3 disp=Mp3 model=pmos body=VDD}
C {n2s_nmos3.sym} 600 400 0 0 {name=Mn4 disp=Mn4 model=nmos body=VSS}
C {n2s_nmos4.sym} 480 280 0 1 {name=Mn1 disp=Mn1 model=nmos}
C {n2s_pmos4.sym} 350 190 0 1 {name=Mp1 disp=Mp1 model=pmos}
C {n2s_vdd.sym} 640 80 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 440 470 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 440 80 0 0 {name=n2s_v14 lab=VDD}
C {n2s_vdd.sym} 270 80 0 0 {name=n2s_v15 lab=VDD}
C {n2s_gnd.sym} 640 470 0 0 {name=n2s_g16 lab=VSS}
C {n2s_lab_pin.sym} 640 350 0 0 {name=n2s_l17 lab=VB2}
C {n2s_lab_pin.sym} 650 310 0 0 {name=n2s_l18 lab=VB2}
C {n2s_lab_pin.sym} 190 260 0 0 {name=n2s_l19 lab=VB2}
C {n2s_lab_pin.sym} 640 390 0 0 {name=n2s_l20 lab=VB2}
C {n2s_lab_pin.sym} 490 220 0 0 {name=n2s_l21 lab=Vb4}
C {n2s_lab_pin.sym} 490 310 0 0 {name=n2s_l22 lab=Vb5}
