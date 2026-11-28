v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 710 90 710 100 {lab=VDD}
N 230 90 230 100 {lab=VDD}
N 410 90 410 100 {lab=VDD}
N 710 380 710 390 {lab=VSS}
N 840 280 840 290 {lab=VSS}
N 310 380 310 390 {lab=VSS}
N 770 280 770 290 {lab=VSS}
N 450 210 450 220 {lab=net88}
N 660 130 670 130 {lab=net88}
N 410 160 410 170 {lab=net88}
N 570 220 580 220 {lab=net88}
N 140 250 150 250 {lab=Vin1}
N 510 80 510 250 {lab=Vin2}
N 490 250 510 250 {lab=Vin2}
N 270 130 280 130 {lab=net38}
N 190 170 230 170 {lab=net38}
N 190 170 190 220 {lab=net38}
N 230 160 230 170 {lab=net38}
N 230 170 280 170 {lab=net38}
N 280 130 280 170 {lab=net38}
N 280 130 370 130 {lab=net38}
N 660 350 670 350 {lab=Vbias}
N 660 350 660 400 {lab=Vbias}
N 350 350 660 350 {lab=Vbias}
N 710 220 710 320 {lab=Vout}
N 770 200 770 210 {lab=Vout}
N 710 200 770 200 {lab=Vout}
N 770 210 770 220 {lab=Vout}
N 770 210 840 210 {lab=Vout}
N 640 220 710 220 {lab=Vout}
N 710 200 710 220 {lab=Vout}
N 710 160 710 200 {lab=Vout}
N 840 200 840 210 {lab=Vout}
N 840 200 860 200 {lab=Vout}
N 840 210 840 220 {lab=Vout}
N 310 310 310 320 {lab=net33}
N 310 300 310 310 {lab=net33}
N 190 300 310 300 {lab=net33}
N 190 290 190 300 {lab=net33}
N 310 310 450 310 {lab=net33}
N 450 290 450 310 {lab=net33}
N 190 280 190 290 {lab=net33}
N 190 290 200 290 {lab=net33}
N 200 250 200 290 {lab=net33}
N 190 250 200 250 {lab=net33}
N 450 280 450 290 {lab=net33}
N 440 290 450 290 {lab=net33}
N 440 250 440 290 {lab=net33}
N 440 250 450 250 {lab=net33}
C {n2s_iopin.sym} 660 400 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 140 250 0 0 {name=n2s_p2 lab=Vin1}
C {n2s_iopin.sym} 510 80 0 0 {name=n2s_p3 lab=Vin2}
C {n2s_iopin.sym} 860 200 0 1 {name=n2s_p4 lab=Vout}
C {n2s_iopin.sym} 110 80 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 110 110 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos4.sym} 490 220 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_nmos3.sym} 670 320 0 0 {name=M6 disp=M6 model=nmos body=VSS}
C {n2s_pmos3.sym} 670 100 0 0 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 270 100 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_nmos4.sym} 150 220 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_cap_v.sym} 830 220 0 0 {name=CL disp=CL value=""}
C {n2s_pmos3.sym} 370 100 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_nmos3.sym} 350 320 0 1 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_cap_h.sym} 580 210 0 0 {name=Cm disp=Cm value=""}
C {n2s_res_v.sym} 760 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_gnd.sym} 710 390 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 710 90 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 230 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 840 290 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 410 90 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 310 390 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 770 290 0 0 {name=n2s_g13 lab=VSS}
C {n2s_lab_pin.sym} 450 210 0 0 {name=n2s_l14 lab=net88}
C {n2s_lab_pin.sym} 660 130 0 1 {name=n2s_l15 lab=net88}
C {n2s_lab_pin.sym} 410 170 0 0 {name=n2s_l16 lab=net88}
C {n2s_lab_pin.sym} 570 220 0 1 {name=n2s_l17 lab=net88}
