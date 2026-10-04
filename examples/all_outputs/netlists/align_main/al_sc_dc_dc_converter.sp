* sc_dc_dc_converter
m8 vout phi1 net7 vss NMOS
m7 net7 phi2 vss vss NMOS
m6 vout phi2 net8 vss NMOS
m5 net9 phi1 net8 vss NMOS
m4 net9 phi2 vss vss NMOS
m3 vout phi2 net10 vss NMOS
m0 net10 phi1 vin vss NMOS
c1 net8 net7 1e-12
c0 net10 net9 1e-12
.end
