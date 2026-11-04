* top
*n2s:version 1
*n2s:map inst M.x1.M1 x1/M1
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x1.Mdummy1 x1/Mdummy1
*n2s:map inst M.x1.Mdummy2 x1/Mdummy2
*n2s:map inst M.x2.M1 x2/M1
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x2.Mdummy1 x2/Mdummy1
*n2s:map inst M.x2.Mdummy2 x2/Mdummy2
*n2s:map inst M.x3.M1_ x3/M1_
*n2s:map inst M.x3.M2_ x3/M2_
*n2s:map inst M.x4.M1_ x4/M1_
*n2s:map inst M.x4.M2_ x4/M2_
*.opin do_spdt_ctrl_n
*.iopin VDD
*.ipin di_spdt_ctrl
*.iopin VSS
*.iopin v_c
*.iopin v_b
*.iopin v_a
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top do_spdt_ctrl_n VDD di_spdt_ctrl VSS v_c v_b v_a
M.x2.Mdummy1 VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x3.M2_ v_a do_spdt_ctrl_n v_c VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x4.M1_ v_b do_spdt_ctrl_n v_c VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
M.x1.M1 do_spdt_ctrl_n di_spdt_ctrl VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x4.M2_ v_b spdt_ctrl_buf v_c VDD sg13_lv_pmos w=36.0u l=0.13u ng=6 m=1
M.x2.Mdummy2 VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x1.Mdummy2 VDD VDD VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x2.M1 spdt_ctrl_buf do_spdt_ctrl_n VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x1.Mdummy1 VSS VSS VSS VSS sg13_lv_nmos w=2.0u l=0.13u ng=2 m=1
M.x2.M2 spdt_ctrl_buf do_spdt_ctrl_n VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x1.M2 do_spdt_ctrl_n di_spdt_ctrl VDD VDD sg13_lv_pmos w=12.0u l=0.13u ng=2 m=1
M.x3.M1_ v_a spdt_ctrl_buf v_c VSS sg13_lv_nmos w=6.0u l=0.13u ng=6 m=1
.ends top
.end
