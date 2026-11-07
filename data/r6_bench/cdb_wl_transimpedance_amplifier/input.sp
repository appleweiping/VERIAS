* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt transimpedance_amplifier vin vout vps vgnd
MN1 n1 vin vgnd vgnd nmos m=1 l=14n nfin=12 nf=1
MN0 vout vin n1 vgnd nmos m=1 l=14n nfin=12 nf=1
MP1 n2 vin vps vps pmos m=1 l=14n nfin=12 nf=1
MP0 vout vin n2 vps pmos m=1 l=14n nfin=12 nf=1
R0 vin vout resistor r=100
.ends transimpedance_amplifier
.end
