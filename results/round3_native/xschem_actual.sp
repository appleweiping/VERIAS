** sch_path: /tmp/n2s_bundle_eh2w1m5i/native_smoke.sch
**.subckt native_smoke vin vout
*.iopin vin
*.iopin vout
R3 vin net1 5k
R1 vin vout 1k
V1 vin 0 DC 1.8 AC 1
M1 net1 vout 0 0 nch w=1u l=0.18u m=2
R2 vout 0 2k
**** begin user architecture code

.model nch nmos (level=1)

**** end user architecture code
**.ends
.end
