.subckt base_Comparator__Comparator_06 VSS Vin_p clk clki out_m out_p vin_n VDD
M7 yn clki VDD VDD pmos
M20 out_m clk VSS VSS nmos
M18 out_m out_p VSS VSS nmos
M16 out_m yn left_stack left_stack pmos
M5 yn yp VDD VDD pmos
M10 right_mid xp yp yp pmos
M3 xn clk VSS VSS nmos
M8 yp clki VDD VDD pmos
M14 left_stack out_p VDD VDD pmos
MO tail_p clk VDD VDD pmos
M17 out_p yp right_stack right_stack pmos
M15 right_stack out_m VDD VDD pmos
M6 yp yn VDD VDD pmos
M13 tail_n clki VSS VSS nmos
M4 xp clk VSS VSS nmos
M2 xp vin_n tail_p tail_p pmos
M9 left_mid xn yn yn pmos
M1 xn Vin_p tail_p tail_p pmos
M21 out_p clk VSS VSS nmos
M11 left_mid yp tail_n tail_n nmos
M12 right_mid yn tail_n tail_n nmos
M19 out_p out_m VSS VSS nmos
.ends base_Comparator__Comparator_06
.end
