v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 110 210 110 {lab=net3}
N -30 90 40 90 {lab=Vref}
N 20 110 40 110 {lab=net4}
N 20 110 20 250 {lab=net4}
N 20 250 250 250 {lab=net4}
N 250 230 250 250 {lab=net4}
N 250 250 250 280 {lab=net4}
N 250 140 250 150 {lab=Vout}
N 250 150 250 170 {lab=Vout}
N 250 150 350 150 {lab=Vout}
N 250 340 250 380 {lab=VSS}
N 80 30 160 30 {lab=Vin}
N 100 90 160 90 {lab=Vin}
N 160 30 250 30 {lab=Vin}
N 160 30 160 90 {lab=Vin}
N 250 30 250 80 {lab=Vin}
C {n2s_ipin.sym} 80 30 0 0 {name=n2s_p1 lab=Vin}
C {n2s_ipin.sym} -30 90 0 0 {name=n2s_p2 lab=Vref}
C {n2s_opin.sym} 350 150 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} -30 520 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos3.sym} 210 80 0 0 {name=MV_1 disp=MV_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_sub4.sym} 100 130 2 0 {name=XV_2 disp=XV_2 model=opamp}
C {n2s_res_v.sym} 240 280 0 0 {name=RHJ disp=RHJ value=""}
C {n2s_res_v.sym} 240 170 0 0 {name=R1 disp=R1 value=""}
C {n2s_vdd.sym} 160 30 0 0 {name=n2s_v5 lab=Vin}
C {n2s_gnd.sym} 250 380 0 0 {name=n2s_g6 lab=VSS}
