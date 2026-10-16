* top
.subckt top vin out1 out2 vss
RXleft/Xsame/R1 vin xleft/xsame/internal 1E+3
RXleft/Xsame/R2 xleft/xsame/internal out1 2k
RXleft/Xsame/R3 vin xleft/xsame/drain 5k
RXleft/Xsame/R4 out1 vss 3k
CXleft/Xsame/C1 out1 vss 1p
MXleft/Xsame/M1 xleft/xsame/drain xleft/xsame/internal vss vss nch w=1u l=0.18u m=2
RXright/Xsame/R1 vin xright/xsame/internal 1.5E+3
RXright/Xsame/R2 xright/xsame/internal out2 2k
RXright/Xsame/R3 vin xright/xsame/drain 5k
RXright/Xsame/R4 out2 vss 3k
CXright/Xsame/C1 out2 vss 1p
MXright/Xsame/M1 xright/xsame/drain xright/xsame/internal vss vss nch w=1u l=0.18u m=2
.ends top
.end
