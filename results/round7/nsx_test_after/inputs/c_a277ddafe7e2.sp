* top
*n2s:version 1
*.iopin VDD
*.ipin IN
*.opin OUT
*.iopin VSS
*.iopin VBIAS_IN
*.iopin VBIAS_OUT
*.iopin IBIAS_IN
.model rfcmim c
.model rfnmos nmos
.model rppd r
.model rsil r
.subckt top VDD IN OUT VSS VBIAS_IN VBIAS_OUT IBIAS_IN
C2 net2 VBIAS_OUT rfcmim w=60.0e-6 l=55.0e-6 wfeed=5.0e-6 n2s_b=VSS
R2 VDD net1 rppd w=0.5e-6 l=1.8e-6 m=1 b=0 n2s_b=sub!
M1 net3 VDD OUT VSS rfnmos w=200.0u l=0.36u ng=200 m=1 rfmode=1
R3 net1 VBIAS_OUT rppd w=0.5e-6 l=3.6e-6 m=1 b=0 n2s_b=sub!
C1 net2 VBIAS_OUT rfcmim w=60.0e-6 l=55.0e-6 wfeed=5.0e-6 n2s_b=VSS
M3 VSS net1 net1 VSS rfnmos w=10.0u l=0.36u ng=5 m=1 rfmode=1
R1 IN net2 rsil w=0.5e-6 l=2.4e-6 m=1 b=0 n2s_b=sub!
M2 IBIAS_IN VBIAS_IN net3 VSS rfnmos w=200.0u l=0.36u ng=200 m=1 rfmode=1
.ends top
.end
