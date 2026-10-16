* complete divider and sized transistor
.subckt native_smoke vin vout
V1 vin 0 DC 1.8 AC 1
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.ends native_smoke
.model nch nmos level=1
.end
