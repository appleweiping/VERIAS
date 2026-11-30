v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 550 100 550 110 {lab=VDD}
N 430 100 430 110 {lab=VDD}
N 270 100 270 110 {lab=VDD}
N 430 460 430 470 {lab=VSS}
N 550 460 550 470 {lab=VSS}
N 140 230 150 230 {lab=VN}
N 550 170 550 200 {lab=net10}
N 430 170 430 200 {lab=net9}
N 550 270 560 270 {lab=Vo2}
N 550 260 550 270 {lab=Vo2}
N 550 270 550 310 {lab=Vo2}
N 500 430 510 430 {lab=BIAS2}
N 500 430 500 480 {lab=BIAS2}
N 470 430 500 430 {lab=BIAS2}
N 470 140 500 140 {lab=Vb3}
N 500 90 500 140 {lab=Vb3}
N 500 140 510 140 {lab=Vb3}
N 140 140 230 140 {lab=Vb1}
N 500 190 500 230 {lab=Vb4}
N 500 190 560 190 {lab=Vb4}
N 470 230 500 230 {lab=Vb4}
N 500 230 510 230 {lab=Vb4}
N 500 300 560 300 {lab=Vb5}
N 500 300 500 340 {lab=Vb5}
N 500 340 510 340 {lab=Vb5}
N 470 340 500 340 {lab=Vb5}
N 360 90 360 230 {lab=VIN}
N 350 230 360 230 {lab=VIN}
N 430 270 430 310 {lab=V01}
N 410 90 410 110 {lab=V01}
N 400 110 410 110 {lab=V01}
N 400 110 400 270 {lab=V01}
N 400 270 430 270 {lab=V01}
N 430 260 430 270 {lab=V01}
N 430 380 430 400 {lab=net19}
N 310 380 430 380 {lab=net19}
N 310 260 310 380 {lab=net19}
N 430 370 430 380 {lab=net19}
N 310 190 310 200 {lab=net8}
N 270 190 310 190 {lab=net8}
N 270 180 270 190 {lab=net8}
N 190 180 190 200 {lab=net8}
N 190 180 270 180 {lab=net8}
N 270 170 270 180 {lab=net8}
N 550 390 550 400 {lab=VB2}
N 550 370 550 390 {lab=VB2}
N 190 260 190 390 {lab=VB2}
N 190 390 550 390 {lab=VB2}
C {n2s_iopin.sym} 500 480 0 0 {name=n2s_p1 lab=BIAS2}
C {n2s_iopin.sym} 410 90 0 0 {name=n2s_p2 lab=V01}
C {n2s_iopin.sym} 360 90 0 0 {name=n2s_p3 lab=VIN}
C {n2s_iopin.sym} 140 230 0 0 {name=n2s_p4 lab=VN}
C {n2s_iopin.sym} 140 140 0 0 {name=n2s_p5 lab=Vb1}
C {n2s_iopin.sym} 500 90 0 0 {name=n2s_p6 lab=Vb3}
C {n2s_iopin.sym} 560 190 0 1 {name=n2s_p7 lab=Vb4}
C {n2s_iopin.sym} 560 300 0 1 {name=n2s_p8 lab=Vb5}
C {n2s_iopin.sym} 560 270 0 1 {name=n2s_p9 lab=Vo2}
C {n2s_iopin.sym} 110 90 0 0 {name=n2s_p10 lab=VDD}
C {n2s_iopin.sym} 110 120 0 0 {name=n2s_p11 lab=VSS}
C {n2s_pmos3.sym} 510 110 0 0 {name=Mps disp=Mps model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 470 400 0 1 {name=Mn3 disp=Mn3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 110 0 1 {name=Mp4 disp=Mp4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 510 200 0 0 {name=Mp7 disp=Mp7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 200 0 1 {name=Mp6 disp=Mp6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 310 0 0 {name=Mn2 disp=Mn2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 150 200 0 0 {name=Mpi disp=Mpi model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 230 110 0 0 {name=Mp3 disp=Mp3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 400 0 0 {name=Mn4 disp=Mn4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 470 310 0 1 {name=Mn1 disp=Mn1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 350 200 0 1 {name=Mp1 disp=Mp1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 550 100 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 430 470 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 430 100 0 0 {name=n2s_v14 lab=VDD}
C {n2s_vdd.sym} 270 100 0 0 {name=n2s_v15 lab=VDD}
C {n2s_gnd.sym} 550 470 0 0 {name=n2s_g16 lab=VSS}
