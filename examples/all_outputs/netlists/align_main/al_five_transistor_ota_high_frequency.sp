* five_transistor_ota_high_frequency
m5 vout_ota net19 vdd_ota vdd_ota PMOS
m4 net19 net19 vdd_ota vdd_ota PMOS
m3 id_ota id_ota vss_ota vss_ota NMOS
m2 net017 id_ota vss_ota vss_ota NMOS
m1 vout_ota vinn_ota net017 vss_ota NMOS
m0 net19 vinp_ota net017 vss_ota NMOS
.end
