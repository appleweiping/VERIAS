* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt NOR GND VDD VIN1 VIN2 VOUT
M0 VOUT VIN1 GND GND nmos l=60n w=150.0n m=1 nf=1
M1 VOUT VIN2 GND GND nmos l=60n w=150.0n m=1 nf=1
M3 VOUT VIN1 net14 VDD pmos l=60n w=600n m=1 nf=1
M2 net14 VIN2 VDD VDD pmos l=60n w=600n m=1 nf=1
.ends NOR
.subckt INV1x GND VDD VIN VOUT
M0 VOUT VIN GND GND nmos l=60n w=120.0n m=1 nf=1
M1 VOUT VIN VDD VDD pmos l=60n w=240.0n m=1 nf=1
.ends INV1x
.subckt INV_L2x GND VDD VIN VOUT
M0 VOUT VIN GND GND nmos l=120.0n w=120.0n m=1 nf=1
M1 VOUT VIN VDD VDD pmos l=120.0n w=240.0n m=1 nf=1
.ends INV_L2x
.subckt NAND GND VDD VIN1 VIN2 VOUT
M2 VOUT VIN1 net16 GND nmos l=60n w=240.0n m=1 nf=1
M3 net16 VIN2 GND GND nmos l=60n w=240.0n m=1 nf=1
M0 VOUT VIN1 VDD VDD pmos l=60n w=240.0n m=1 nf=1
M1 VOUT VIN2 VDD VDD pmos l=60n w=240.0n m=1 nf=1
.ends NAND
.subckt NON_OVLP3 VDD GND CLK A B C D
XI36 GND VDD net06 CLK A NOR
XI1 GND VDD net011 net010 B NOR
XI37 GND VDD CLK net010 INV1x
XI43 GND VDD net010 net012 INV1x
XI39 GND VDD net09 net011 INV_L2x
XI40 GND VDD B net08 INV_L2x
XI41 GND VDD net08 net06 INV_L2x
XI38 GND VDD A net09 INV_L2x
XI44 GND VDD D net010 C NAND
XI45 GND VDD C net012 D NAND
.ends NON_OVLP3
.end
