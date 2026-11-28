.subckt base_DIDO__dido_medium_04 VDD VSS VIN BIAS2 V01 VN Vb1 Vb3 Vb4 Vb5 Vo2
Mps net10 Vb3 VDD VDD pmos
Mn3 net19 BIAS2 VSS VSS nmos
Mp4 net9 Vb3 VDD VDD pmos
Mp7 Vo2 Vb4 net10 net10 pmos
Mp6 V01 Vb4 net9 net9 pmos
Mn2 Vo2 Vb5 VB2 VB2 nmos
Mpi VB2 VN net8 net8 pmos
Mp3 net8 Vb1 VDD VDD pmos
Mn4 VB2 BIAS2 VSS VSS nmos
Mn1 V01 Vb5 net19 net19 nmos
Mp1 net19 VIN net8 net8 pmos
.ends base_DIDO__dido_medium_04
.end
