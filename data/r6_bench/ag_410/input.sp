* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_410 VDD VSS VIN1 VIN2 VOUT1 VOUT2 IB1 IB2 IB3
M5 VDD VOUT2 IB3 VSS nmos4
M4 VDD VOUT1 IB2 VSS nmos4
M0 VOUT1 VIN1 IB1 VSS nmos4
M1 VOUT2 VIN2 IB1 VSS nmos4
M3 VOUT2 IB3 VDD VDD pmos4
M2 VOUT1 IB2 VDD VDD pmos4
.ends ag_410
.end
