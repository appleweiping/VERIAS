* native_smoke
*n2s:version 1
**.subckt n2s_top vin vout
.model nch nmos (level=1)
V1 vin 0 DC 1.8 AC 1
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch w=1u l=0.18u m=2
.end