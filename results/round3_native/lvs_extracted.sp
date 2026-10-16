* native_smoke
.subckt native_smoke vin vout
R3 vin d 5k
R1 vin vout 1k
V1 vin 0 DC 1.8 AC 1
M1 d vout 0 0 nch w=1u l=0.18u m=2
R2 vout 0 2k
.ends native_smoke
.end
