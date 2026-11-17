* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt NOR GND VDD VIN1 VIN2 VOUT
M0 VOUT VIN1 GND GND nmos l=60n w=150.0n m=1 nf=1
M1 VOUT VIN2 GND GND nmos l=60n w=150.0n m=1 nf=1
M3 VOUT VIN1 net14 VDD pmos l=60n w=600n m=1 nf=1
M2 net14 VIN2 VDD VDD pmos l=60n w=600n m=1 nf=1
.ends NOR
.subckt Comp VDD GND CLK VINP VINN Q QB
M2 OUT OUTP net021 VDD pmos l=60n w=3u m=1 nf=1
M4 OUTP OUT net020 VDD pmos l=60n w=3u m=1 nf=1
M3 net023 CLK VDD VDD pmos l=60n w=300n m=1 nf=1
XI1 GND VDD OUT Q QB NOR
XI0 GND VDD OUTP QB Q NOR
M0 net020 VINP net023 VDD pch_25 l=20u w=400n m=1 nf=1
M1 net021 VINN net023 VDD pch_25 l=20u w=400n m=1 nf=1
M12 net021 CLK GND GND nmos l=60n w=120.0n m=1 nf=1
M11 net020 CLK GND GND nmos l=60n w=120.0n m=1 nf=1
M10 net020 CLK net021 GND nmos l=60n w=120.0n m=1 nf=1
M9 OUT CLK GND GND nmos l=60n w=200n m=1 nf=1
M6 OUT OUTP GND GND nmos l=60n w=200n m=1 nf=1
M7 OUTP OUT GND GND nmos l=60n w=200n m=1 nf=1
M8 OUTP CLK GND GND nmos l=60n w=200n m=1 nf=1
.ends Comp
.end
