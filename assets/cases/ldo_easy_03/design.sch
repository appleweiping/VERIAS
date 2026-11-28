v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 400 220 410 {lab=VSS}
N 150 230 160 230 {lab=net4}
N 220 330 220 340 {lab=net4}
N 220 270 220 280 {lab=net4}
N 220 190 220 210 {lab=Vout}
N 220 180 220 190 {lab=Vout}
N 220 190 240 190 {lab=Vout}
N 230 290 240 290 {lab=Vref}
N 230 290 230 300 {lab=Vref}
N 160 300 230 300 {lab=Vref}
N 160 250 160 300 {lab=Vref}
N 150 250 160 250 {lab=Vref}
N 80 230 90 230 {lab=net3}
N 80 150 80 230 {lab=net3}
N 80 150 180 150 {lab=net3}
N 60 250 70 250 {lab=Vin}
N 220 110 220 120 {lab=Vin}
N 220 110 250 110 {lab=Vin}
N 250 110 250 150 {lab=Vin}
N 220 150 250 150 {lab=Vin}
N 70 110 220 110 {lab=Vin}
N 70 110 70 250 {lab=Vin}
N 70 250 90 250 {lab=Vin}
C {n2s_iopin.sym} 60 250 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 240 190 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 240 290 0 1 {name=n2s_p3 lab=Vref}
C {n2s_iopin.sym} 30 110 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos4.sym} 180 120 0 0 {name=MV_1 disp=MV_1 model=pmos}
C {n2s_sub4.sym} 90 210 0 0 {name=XV_2 disp=XV_2 model=opamp}
C {n2s_res_v.sym} 210 340 0 0 {name=RHJ disp=RHJ value=""}
C {n2s_res_v.sym} 210 210 0 0 {name=R1 disp=R1 value=""}
C {n2s_gnd.sym} 220 410 0 0 {name=n2s_g5 lab=VSS}
C {n2s_lab_pin.sym} 160 230 0 0 {name=n2s_l6 lab=net4}
C {n2s_lab_pin.sym} 220 330 0 0 {name=n2s_l7 lab=net4}
C {n2s_lab_pin.sym} 220 280 0 0 {name=n2s_l8 lab=net4}
