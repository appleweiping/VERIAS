* top
*n2s:version 1
*.iopin RFN
*.iopin RFP
*.iopin VDC
*.iopin IFP
*.iopin IFN
*.iopin GND
*.iopin IDC
*.iopin OSCN
*.iopin OSCP
*.iopin VCC
*.iopin ICC
*.iopin GND
.model cap_cmim c
.model rppd r
.model sg13_lv_nmos nmos
.subckt top RFN RFP VDC IFP IFN GND IDC OSCN OSCP VCC ICC GND
RL2 VDC RFN rppd w=4.50e-6 l=3.20e-6 m=1 b=0 n2s_b=sub!
M10 net5 ICC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
M7 IDC IDC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
M6 net3 IFN net1 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
L3 VDC LOP 2.006n m=1
R1 VCC OSCN rppd w=4.35e-6 l=1.5e-6 m=1 b=0 n2s_b=sub!
M13 RFN LOP net3 GND sg13_lv_nmos w=60.0u l=0.13u ng=10 m=1
M5 net2 IFP net1 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
M11 ICC ICC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
R4 VDC LON rppd w=4.4e-6 l=1.5e-6 m=1 b=0 n2s_b=sub!
M3 IDC IDC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
R2 VCC OSCP rppd w=4.35e-6 l=1.5e-6 m=1 b=0 n2s_b=sub!
M1 LOP LON net4 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
C3 VCC OSCP cap_cmim w=19.1e-6 l=10.7e-6 m=1
L2 VCC OSCP 2.006n m=1
L4 VDC LON 2.006n m=1
C1 VCC OSCN cap_cmim w=19.1e-6 l=10.7e-6 m=1
M9 net1 IDC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
M16 RFP LOP net2 GND sg13_lv_nmos w=60.0u l=0.13u ng=10 m=1
RL1 VDC RFP rppd w=4.50e-6 l=3.20e-6 m=1 b=0 n2s_b=sub!
M2 net4 IDC GND GND sg13_lv_nmos w=120.0u l=0.13u ng=20 m=1
M15 OSCP OSCN net5 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
M4 LON LOP net4 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
M12 OSCN OSCP net5 GND sg13_lv_nmos w=90.0u l=0.13u ng=15 m=1
C4 VDC LOP cap_cmim w=11.745e-6 l=9.445e-6 m=1
C2 VDC LON cap_cmim w=11.745e-6 l=9.445e-6 m=1
M8 RFN LON net2 GND sg13_lv_nmos w=60.0u l=0.13u ng=10 m=1
R3 VDC LOP rppd w=4.4e-6 l=1.5e-6 m=1 b=0 n2s_b=sub!
L1 VCC OSCN 2.006n m=1
M14 RFP LON net3 GND sg13_lv_nmos w=60.0u l=0.13u ng=10 m=1
.ends top
.end
