* top
*n2s:version 1
*n2s:map inst M.x1.M1__ x1/M1__
*n2s:map inst M.x1.M2__ x1/M2__
*n2s:map inst M.x1.Mdummy1__ x1/Mdummy1__
*n2s:map inst M.x1.Mdummy2__ x1/Mdummy2__
*n2s:map inst M.x11.M1 x11/M1
*n2s:map inst M.x11.M2 x11/M2
*n2s:map inst M.x11.Mdummy1 x11/Mdummy1
*n2s:map inst M.x11.Mdummy2 x11/Mdummy2
*n2s:map inst M.x15.M1___ x15/M1___
*n2s:map inst M.x15.M2___ x15/M2___
*n2s:map inst M.x16.x1.M1____ x16/x1/M1____
*n2s:map inst M.x16.x1.M2____ x16/x1/M2____
*n2s:map inst M.x16.x1.Mdummy1___ x16/x1/Mdummy1___
*n2s:map inst M.x16.x1.Mdummy2___ x16/x1/Mdummy2___
*n2s:map inst M.x16.x2.M1____ x16/x2/M1____
*n2s:map inst M.x16.x2.M2____ x16/x2/M2____
*n2s:map inst M.x16.x2.Mdummy1___ x16/x2/Mdummy1___
*n2s:map inst M.x16.x2.Mdummy2___ x16/x2/Mdummy2___
*n2s:map inst M.x16.x3.M1_____ x16/x3/M1_____
*n2s:map inst M.x16.x3.M2_____ x16/x3/M2_____
*n2s:map inst M.x16.x4.M1_____ x16/x4/M1_____
*n2s:map inst M.x16.x4.M2_____ x16/x4/M2_____
*n2s:map inst M.x18.M1___ x18/M1___
*n2s:map inst M.x18.M2___ x18/M2___
*n2s:map inst M.x2.M1 x2/M1
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x2.Mdummy1 x2/Mdummy1
*n2s:map inst M.x2.Mdummy2 x2/Mdummy2
*n2s:map inst M.x5.M1__ x5/M1__
*n2s:map inst M.x5.M2__ x5/M2__
*n2s:map inst M.x5.Mdummy1__ x5/Mdummy1__
*n2s:map inst M.x5.Mdummy2__ x5/Mdummy2__
*n2s:map inst M.x6.M1 x6/M1
*n2s:map inst M.x6.M2 x6/M2
*n2s:map inst M.x6.Mdummy1 x6/Mdummy1
*n2s:map inst M.x6.Mdummy2 x6/Mdummy2
*n2s:map inst M.x8.M1__ x8/M1__
*n2s:map inst M.x8.M2__ x8/M2__
*n2s:map inst M.x8.Mdummy1__ x8/Mdummy1__
*n2s:map inst M.x8.Mdummy2__ x8/Mdummy2__
*n2s:map inst M.x9.M1_ x9/M1_
*n2s:map inst M.x9.M2_ x9/M2_
*n2s:map inst M.x9.Mdummy1_ x9/Mdummy1_
*n2s:map inst M.x9.Mdummy2_ x9/Mdummy2_
*.ipin vinp
*.iopin VDD
*.iopin VSS
*.opin voutn
*.ipin di_ota_en
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top vinp VDD VSS voutn di_ota_en
M.x16.x2.M1____ x16/spdt_ctrl_buf ota_en_n_1 VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x11.Mdummy2 VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x16.x1.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x6.Mdummy2 VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x1.M1__ net2 net1 VSS VSS sg13_lv_nmos w=6.0u l=1.0u ng=6 m=1
M.x16.x3.M2_____ vinp ota_en_n_1 node_vinp VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x2.Mdummy1 VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x15.M2___ net1 ota_en_n_1 net2 VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x1.M2__ net2 net1 VDD VDD sg13_lv_pmos w=36.0u l=1.0u ng=6 m=1
M.x5.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x2.Mdummy2 VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x9.M2_ net1 node_vinp VDD VDD sg13_lv_pmos w=60.0u l=1.0u ng=10 m=1
M.x6.Mdummy1 VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x16.x3.M1_____ vinp x16/spdt_ctrl_buf node_vinp VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x16.x1.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x18.M2___ net3 ota_en_n_1 net4 VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x9.Mdummy2_ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x2.M2 voutn node_vinp VDD VDD sg13_lv_pmos w=120.0u l=1.0u ng=20 m=1
M.x8.M2__ net2 net4 VDD VDD sg13_lv_pmos w=36.0u l=1.0u ng=6 m=1
M.x5.M1__ net4 net3 VSS VSS sg13_lv_nmos w=6.0u l=1.0u ng=6 m=1
M.x9.Mdummy1_ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x16.x2.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x6.M2 voutn net2 VDD VDD sg13_lv_pmos w=120.0u l=1.0u ng=20 m=1
M.x8.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x16.x4.M2_____ VDD x16/spdt_ctrl_buf node_vinp VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x16.x1.M1____ ota_en_n_1 di_ota_en VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x16.x1.M2____ ota_en_n_1 di_ota_en VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x1.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
M.x6.M1 voutn net2 VSS VSS sg13_lv_nmos w=20.0u l=1.0u ng=20 m=1
M.x11.M2 net3 voutn VDD VDD sg13_lv_pmos w=120.0u l=1.0u ng=20 m=1
M.x16.x2.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x16.x4.M1_____ VDD ota_en_n_1 node_vinp VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x18.M1___ net3 di_ota_en net4 VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x5.M2__ net4 net3 VDD VDD sg13_lv_pmos w=36.0u l=1.0u ng=6 m=1
M.x2.M1 voutn node_vinp VSS VSS sg13_lv_nmos w=20.0u l=1.0u ng=20 m=1
M.x9.M1_ net1 node_vinp VSS VSS sg13_lv_nmos w=10.0u l=1.0u ng=10 m=1
M.x11.Mdummy1 VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x1.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x8.M1__ net2 net4 VSS VSS sg13_lv_nmos w=6.0u l=1.0u ng=6 m=1
M.x8.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=1.0u ng=2 m=1
M.x16.x2.M2____ x16/spdt_ctrl_buf ota_en_n_1 VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x11.M1 net3 voutn VSS VSS sg13_lv_nmos w=20.0u l=1.0u ng=20 m=1
M.x15.M1___ net1 di_ota_en net2 VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x5.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=1.0u ng=2 m=1
.ends top
.end
