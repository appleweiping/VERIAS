* top
*n2s:version 1
*.iopin VPWR
*.iopin VPB
*.iopin VGND
*.iopin VNB
*.ipin en
*.opin bias_n
*.opin bias_p
*.ipin enb
.model rhigh r
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VPWR VPB VGND VNB en bias_n bias_p enb
M8 dio_mid dio_mid VPWR VPB sg13_lv_pmos w=0.5u l=0.15u ng=1 m=1
M4 bias_p bias_n net1 VNB sg13_lv_nmos w=1.0u l=1.0u ng=1 m=1
M10 bias_p kick kick_sw VNB sg13_lv_nmos w=0.5u l=0.15u ng=1 m=1
M6 bias_n bias_n VGND VNB sg13_lv_nmos w=1.0u l=1.0u ng=1 m=1
M3 bias_n enb VGND VNB sg13_lv_nmos w=0.5u l=0.15u ng=1 m=1
M1 bias_n bias_p res_bot VPB sg13_lv_pmos w=4.0u l=1.0u ng=1 m=1
R1 net1 VGND rhigh w=1.0e-6 l=12.0e-6 m=1 b=0 n2s_b=sub!
M5 kick en VPWR VPB sg13_lv_pmos w=0.5u l=0.15u ng=1 m=1
M7 kick kick dio_mid VPB sg13_lv_pmos w=0.5u l=0.15u ng=1 m=1
M12 bias_p en VPWR VPB sg13_lv_pmos w=0.5u l=0.15u ng=1 m=1
R2 VPWR res_bot rhigh w=1.0e-6 l=12.0e-6 m=1 b=0 n2s_b=sub!
M2 kick bias_n VGND VNB sg13_lv_nmos w=1.0u l=1.0u ng=1 m=1
M11 bias_p bias_p VPWR VPB sg13_lv_pmos w=2.0u l=1.0u ng=1 m=1
M9 kick_sw en VGND VNB sg13_lv_nmos w=0.5u l=0.15u ng=1 m=1
.ends top
.end
