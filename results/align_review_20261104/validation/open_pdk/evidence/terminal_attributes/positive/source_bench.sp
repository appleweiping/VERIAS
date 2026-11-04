* audited DUT and explicitly supplied common bench
* open_pdk_synthetic: explicit SKY130 CMOS inverter, not an ALIGN port
.subckt sky130_inverter vin vout vdd vss
XN vout vin vss vss sky130_fd_pr__nfet_01v8 w=1 l=0.15 nf=2 m=3 ad=0.2 as=0.3 pd=1 ps=2
XP vout vin vdd vdd sky130_fd_pr__pfet_01v8 w=2 l=0.15 nf=2 m=3 ad=0.2 as=0.3 pd=1 ps=2
.ends sky130_inverter

Vdd vdd 0 1.8
Vin vin 0 DC 0.9 AC 1 PULSE(0 1.8 10n 1n 1n 30n 60n)
Cload vout 0 10f
Xdut vin vout vdd 0 sky130_inverter
.temp 27
.end
