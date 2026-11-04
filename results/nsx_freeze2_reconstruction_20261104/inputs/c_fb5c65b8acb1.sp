* top
*n2s:version 1
*n2s:map inst M.x1.x1.M1____ x1/x1/M1____
*n2s:map inst M.x1.x1.M2____ x1/x1/M2____
*n2s:map inst M.x1.x1.Mdummy1___ x1/x1/Mdummy1___
*n2s:map inst M.x1.x1.Mdummy2___ x1/x1/Mdummy2___
*n2s:map inst M.x1.x10.M1____ x1/x10/M1____
*n2s:map inst M.x1.x10.M2____ x1/x10/M2____
*n2s:map inst M.x1.x10.Mdummy1___ x1/x10/Mdummy1___
*n2s:map inst M.x1.x10.Mdummy2___ x1/x10/Mdummy2___
*n2s:map inst M.x1.x11.M1__ x1/x11/M1__
*n2s:map inst M.x1.x11.M2__ x1/x11/M2__
*n2s:map inst M.x1.x11.Mdummy1_ x1/x11/Mdummy1_
*n2s:map inst M.x1.x11.Mdummy2_ x1/x11/Mdummy2_
*n2s:map inst M.x1.x12.M1_____ x1/x12/M1_____
*n2s:map inst M.x1.x12.M2_____ x1/x12/M2_____
*n2s:map inst M.x1.x12.Mdummy1____ x1/x12/Mdummy1____
*n2s:map inst M.x1.x12.Mdummy2____ x1/x12/Mdummy2____
*n2s:map inst M.x1.x13.M1___ x1/x13/M1___
*n2s:map inst M.x1.x13.M2___ x1/x13/M2___
*n2s:map inst M.x1.x13.Mdummy1__ x1/x13/Mdummy1__
*n2s:map inst M.x1.x13.Mdummy2__ x1/x13/Mdummy2__
*n2s:map inst M.x1.x14.M1___ x1/x14/M1___
*n2s:map inst M.x1.x14.M2___ x1/x14/M2___
*n2s:map inst M.x1.x14.Mdummy1__ x1/x14/Mdummy1__
*n2s:map inst M.x1.x14.Mdummy2__ x1/x14/Mdummy2__
*n2s:map inst M.x1.x2.M1____ x1/x2/M1____
*n2s:map inst M.x1.x2.M2____ x1/x2/M2____
*n2s:map inst M.x1.x2.Mdummy1___ x1/x2/Mdummy1___
*n2s:map inst M.x1.x2.Mdummy2___ x1/x2/Mdummy2___
*n2s:map inst M.x1.x3.M1_ x1/x3/M1_
*n2s:map inst M.x1.x3.M2_ x1/x3/M2_
*n2s:map inst M.x1.x4.M1____ x1/x4/M1____
*n2s:map inst M.x1.x4.M2____ x1/x4/M2____
*n2s:map inst M.x1.x4.Mdummy1___ x1/x4/Mdummy1___
*n2s:map inst M.x1.x4.Mdummy2___ x1/x4/Mdummy2___
*n2s:map inst M.x1.x5.M1___ x1/x5/M1___
*n2s:map inst M.x1.x5.M2___ x1/x5/M2___
*n2s:map inst M.x1.x5.Mdummy1__ x1/x5/Mdummy1__
*n2s:map inst M.x1.x5.Mdummy2__ x1/x5/Mdummy2__
*n2s:map inst M.x1.x6.M1___ x1/x6/M1___
*n2s:map inst M.x1.x6.M2___ x1/x6/M2___
*n2s:map inst M.x1.x6.Mdummy1__ x1/x6/Mdummy1__
*n2s:map inst M.x1.x6.Mdummy2__ x1/x6/Mdummy2__
*n2s:map inst M.x1.x7.M1____ x1/x7/M1____
*n2s:map inst M.x1.x7.M2____ x1/x7/M2____
*n2s:map inst M.x1.x7.Mdummy1___ x1/x7/Mdummy1___
*n2s:map inst M.x1.x7.Mdummy2___ x1/x7/Mdummy2___
*n2s:map inst M.x1.x8.M1__ x1/x8/M1__
*n2s:map inst M.x1.x8.M2__ x1/x8/M2__
*n2s:map inst M.x1.x8.Mdummy1_ x1/x8/Mdummy1_
*n2s:map inst M.x1.x8.Mdummy2_ x1/x8/Mdummy2_
*n2s:map inst M.x1.x9.M1_____ x1/x9/M1_____
*n2s:map inst M.x1.x9.M2_____ x1/x9/M2_____
*n2s:map inst M.x1.x9.Mdummy1____ x1/x9/Mdummy1____
*n2s:map inst M.x1.x9.Mdummy2____ x1/x9/Mdummy2____
*n2s:map inst M.x2.M1 x2/M1
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x2.Mdummy1 x2/Mdummy1
*n2s:map inst M.x2.Mdummy2 x2/Mdummy2
*.iopin VDD
*.iopin VSS
*.ipin vinp_IF
*.iopin voutp_RF
*.ipin vinp_LO
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VDD VSS vinp_IF voutp_RF vinp_LO
M.x1.x8.M2__ x1/vscale2p x1/vscale1n VDD VDD sg13_lv_pmos w=54.0u l=0.13u ng=18 m=1
M.x1.x13.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x2.M1____ x1/vcrossp x1/net1 VSS VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.x12.M2_____ vinp_LO_inv x1/vscale2n VDD VDD sg13_lv_pmos w=162.0u l=0.13u ng=54 m=1
M.x1.x9.Mdummy2____ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x10.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x6.M1___ x1/vcrossp x1/vcrossn VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x3.M1_ x1/vse VDD x1/net2 VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.x14.M1___ x1/vse vinp_LO VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x9.M1_____ vinp_LO_buf x1/vscale2p VSS VSS sg13_lv_nmos w=54.0u l=0.13u ng=54 m=1
M.x1.x11.M2__ x1/vscale2n x1/vscale1p VDD VDD sg13_lv_pmos w=54.0u l=0.13u ng=18 m=1
M.x1.x5.M2___ x1/vcrossn x1/vcrossp VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x1.M2____ x1/net1 x1/vse VDD VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
M.x1.x11.M1__ x1/vscale2n x1/vscale1p VSS VSS sg13_lv_nmos w=18.0u l=0.13u ng=18 m=1
M.x1.x12.Mdummy2____ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x13.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x5.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x2.Mdummy1 voutp_RF vinp_LO_inv voutp_RF VSS sg13_lv_nmos w=54.0u l=0.13u ng=18 m=1
M.x1.x14.M2___ x1/vse vinp_LO VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x8.Mdummy2_ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x8.Mdummy1_ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x4.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x10.M2____ x1/vscale1p x1/vcrossn VDD VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
M.x1.x6.M2___ x1/vcrossp x1/vcrossn VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x1.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x4.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x9.Mdummy1____ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x2.M2 vinp_IF vinp_LO_inv voutp_RF VDD sg13_lv_pmos w=324.0u l=0.13u ng=36 m=1
M.x1.x14.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x9.M2_____ vinp_LO_buf x1/vscale2p VDD VDD sg13_lv_pmos w=162.0u l=0.13u ng=54 m=1
M.x1.x5.M1___ x1/vcrossn x1/vcrossp VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x13.M2___ x1/vse vinp_LO VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x11.Mdummy1_ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x6.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x10.M1____ x1/vscale1p x1/vcrossn VSS VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.x4.M2____ x1/vcrossn x1/net2 VDD VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
M.x1.x6.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x4.M1____ x1/vcrossn x1/net2 VSS VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x2.M1 vinp_IF vinp_LO_buf voutp_RF VSS sg13_lv_nmos w=108.0u l=0.13u ng=36 m=1
M.x1.x12.Mdummy1____ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x1.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x7.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x7.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x2.M2____ x1/vcrossp x1/net1 VDD VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
M.x1.x7.M1____ x1/vscale1n x1/vcrossp VSS VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.x12.M1_____ vinp_LO_inv x1/vscale2n VSS VSS sg13_lv_nmos w=54.0u l=0.13u ng=54 m=1
M.x1.x10.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x13.M1___ x1/vse vinp_LO VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x5.Mdummy2__ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x3.M2_ x1/vse VSS x1/net2 VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
M.x2.Mdummy2 voutp_RF vinp_LO_buf voutp_RF VDD sg13_lv_pmos w=162.0u l=0.13u ng=18 m=1
M.x1.x8.M1__ x1/vscale2p x1/vscale1n VSS VSS sg13_lv_nmos w=18.0u l=0.13u ng=18 m=1
M.x1.x11.Mdummy2_ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x14.Mdummy1__ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x1.M1____ x1/net1 x1/vse VSS VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.x2.Mdummy1___ VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.x2.Mdummy2___ VDD VDD VDD VDD sg13_lv_pmos w=6.0u l=0.13u ng=2 m=1
M.x1.x7.M2____ x1/vscale1n x1/vcrossp VDD VDD sg13_lv_pmos w=18.0u l=0.13u ng=6 m=1
.ends top
.end
