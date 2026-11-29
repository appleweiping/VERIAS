v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 30 280 30 {lab=Vin}
N 280 30 280 60 {lab=Vin}
N 280 60 300 60 {lab=Vin}
N 300 60 300 90 {lab=Vin}
N 280 90 300 90 {lab=Vin}
N 80 200 100 200 {lab=net3}
N 80 90 80 200 {lab=net3}
N 80 90 240 90 {lab=net3}
N 70 220 100 220 {lab=Vin}
N 70 30 70 220 {lab=Vin}
N 160 220 220 220 {lab=Vref}
N 280 120 280 150 {lab=Vout}
N 280 150 380 150 {lab=Vout}
N 280 150 280 180 {lab=Vout}
N 280 240 280 270 {lab=net4}
N 160 200 240 200 {lab=net4}
N 240 200 240 250 {lab=net4}
N 240 250 280 250 {lab=net4}
N 280 330 280 350 {lab=VSS}
N 360 350 380 350 {lab=VSS}
C {n2s_ipin.sym} 60 30 0 0 {name=n2s_p1 lab=Vin}
C {n2s_ipin.sym} 220 220 0 1 {name=n2s_p2 lab=Vref}
C {n2s_opin.sym} 380 150 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 360 350 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos4.sym} 240 60 0 0 {name=MV_1 disp=MV_1 model=pmos}
C {n2s_sub4.sym} 100 180 0 0 {name=XV_2 disp=XV_2 model=opamp}
C {n2s_res_v.sym} 270 180 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 270 270 0 0 {name=RHJ disp=RHJ value=""}
C {n2s_lab_pin.sym} 140 30 0 0 {name=n2s_l5 lab=Vin}
C {n2s_gnd.sym} 280 350 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 380 350 0 0 {name=n2s_g7 lab=VSS}
