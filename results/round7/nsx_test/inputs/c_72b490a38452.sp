* top
*n2s:version 1
*n2s:map inst R.xbgrres.R1 xbgrres/R1
*n2s:map inst R.xbgrres.R10 xbgrres/R10
*n2s:map inst R.xbgrres.R11 xbgrres/R11
*n2s:map inst R.xbgrres.R12 xbgrres/R12
*n2s:map inst R.xbgrres.R13 xbgrres/R13
*n2s:map inst R.xbgrres.R14 xbgrres/R14
*n2s:map inst R.xbgrres.R15 xbgrres/R15
*n2s:map inst R.xbgrres.R16 xbgrres/R16
*n2s:map inst R.xbgrres.R17 xbgrres/R17
*n2s:map inst R.xbgrres.R18 xbgrres/R18
*n2s:map inst R.xbgrres.R19 xbgrres/R19
*n2s:map inst R.xbgrres.R2 xbgrres/R2
*n2s:map inst R.xbgrres.R20 xbgrres/R20
*n2s:map inst R.xbgrres.R21 xbgrres/R21
*n2s:map inst R.xbgrres.R22 xbgrres/R22
*n2s:map inst R.xbgrres.R23 xbgrres/R23
*n2s:map inst R.xbgrres.R24 xbgrres/R24
*n2s:map inst R.xbgrres.R25 xbgrres/R25
*n2s:map inst R.xbgrres.R26 xbgrres/R26
*n2s:map inst R.xbgrres.R27 xbgrres/R27
*n2s:map inst R.xbgrres.R28 xbgrres/R28
*n2s:map inst R.xbgrres.R29 xbgrres/R29
*n2s:map inst R.xbgrres.R3 xbgrres/R3
*n2s:map inst R.xbgrres.R30 xbgrres/R30
*n2s:map inst R.xbgrres.R4 xbgrres/R4
*n2s:map inst R.xbgrres.R5 xbgrres/R5
*n2s:map inst R.xbgrres.R6 xbgrres/R6
*n2s:map inst R.xbgrres.R7 xbgrres/R7
*n2s:map inst R.xbgrres.R8 xbgrres/R8
*n2s:map inst R.xbgrres.R9 xbgrres/R9
*.iopin AVDD
*.opin VREF
*.opin IOUT1
*.iopin AVSS
.model pnpMPA pnp
.model rhigh r
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.subckt top AVDD VREF IOUT1 AVSS
R.xbgrres.R3 Vbe2mr xbgrres/net21 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MPSU4 vgsu1 VREF net3 AVDD sg13_hv_pmos w=0.35u l=6u ng=1 m=1
R.xbgrres.R6 xbgrres/net4 xbgrres/net3 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R5 xbgrres/net3 xbgrres/net2 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R26 xbgrres/net20 xbgrres/net19 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R9 xbgrres/net5 xbgrres/net23 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MP9 AVDD AVDD AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=9
R.xbgrres.R17 xbgrres/net24 xbgrres/net12 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R16 xbgrres/net12 xbgrres/net11 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MNSU2 AVDD vgsu1 Vgn AVSS sg13_hv_nmos w=1u l=2u ng=1 m=1
R.xbgrres.R24 xbgrres/net17 xbgrres/net26 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R14 xbgrres/net9 xbgrres/net23 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R13 xbgrres/net10 xbgrres/net9 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R22 xbgrres/net24 xbgrres/net16 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R1 xbgrres/net21 Vbe1 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MP8 IOUT1 Vgp AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=11
MP3 IOUT1 AVDD AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=1
R.xbgrres.R23 xbgrres/net18 xbgrres/net17 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MP1 VREF Vgp AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=3
R.xbgrres.R15 xbgrres/net11 xbgrres/net10 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R20 xbgrres/net15 xbgrres/net14 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R30 AVSS AVSS rhigh w=1.1u l=4u m=9 b=0 n2s_b=AVSS
MN4 Vgp AVSS AVSS AVSS sg13_hv_nmos w=2.6u l=1u ng=1 m=4
MPSU2 net1 VREF AVDD AVDD sg13_hv_pmos w=0.35u l=6u ng=1 m=1
MP5 Vgn Vgp AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=3
MPSU1 net3 VREF net2 AVDD sg13_hv_pmos w=0.35u l=6u ng=1 m=1
R.xbgrres.R19 xbgrres/net13 xbgrres/net25 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MN1 AVSS AVSS AVSS AVSS sg13_hv_nmos w=2.6u l=1u ng=1 m=2
MP6 Vgp Vgp AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=6
R.xbgrres.R10 xbgrres/net7 xbgrres/net6 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R4 xbgrres/net1 Vbe2 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R21 xbgrres/net16 xbgrres/net15 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MP2 Vgn AVDD AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=1
Q1 AVSS AVSS Vbe2 pnpMPA a=2e-12 p=6e-06 m=1
R.xbgrres.R11 xbgrres/net8 xbgrres/net7 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R12 xbgrres/net22 xbgrres/net8 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R18 xbgrres/net14 xbgrres/net13 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MP7 VREF AVDD AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=1
MNSU1 vgsu1 VREF AVSS AVSS sg13_hv_nmos w=1u l=1u ng=1 m=1
MPSU3 net2 VREF net1 AVDD sg13_hv_pmos w=0.35u l=6u ng=1 m=1
MN5 Vgp Vgn Vbe2mr AVSS sg13_hv_nmos w=2.6u l=1u ng=1 m=12
R.xbgrres.R2 xbgrres/net2 xbgrres/net1 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MN3 Vgn AVSS AVSS AVSS sg13_hv_nmos w=2.6u l=1u ng=1 m=2
R.xbgrres.R28 xbgrres/net25 xbgrres/net27 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
Q2 AVSS AVSS Vbe1 pnpMPA a=2e-12 p=6e-06 m=8
MP4 AVDD Vgp AVDD AVDD sg13_hv_pmos w=1u l=4u ng=1 m=4
R.xbgrres.R7 xbgrres/net22 xbgrres/net4 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
MN2 Vgn Vgn Vbe2 AVSS sg13_hv_nmos w=2.6u l=1u ng=1 m=6
R.xbgrres.R8 xbgrres/net6 xbgrres/net5 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
Q3 AVSS AVSS AVSS pnpMPA a=2e-12 p=6e-06 m=2
R.xbgrres.R29 xbgrres/net26 xbgrres/net27 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R27 VREF xbgrres/net20 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
R.xbgrres.R25 xbgrres/net19 xbgrres/net18 rhigh w=1.1u l=4u m=1 b=0 n2s_b=AVSS
.ends top
.end
