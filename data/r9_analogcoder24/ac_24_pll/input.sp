* AnalogCoder ac_24_pll
.model nmos_model nmos (kp=0.0004 level=1 vto=0.4)
.model pmos_model pmos (kp=0.0004 level=1 vto=-0.4)
.subckt pll vdd vss clk_ref UP DN vctrl clk_p clk_n clk_p_45 clk_n_45 clk_p_90 clk_n_90 clk_p_135 clk_n_135
.subckt pfd vdd vss clk_ref clk_fb UP DN
.subckt d_flip_flop_with_rst vdd vss D CLK RSTB Q
.subckt inv vdd vss I O_delay
M0 O I vdd vdd pmos_m
M1 O I vss vss nmos_m
R0 O O_delay 0.01kOhm
C0 O_delay vss 0.1pF
.model nmos_m nmos (kp=0.002 level=1 vto=0.4)
.model pmos_m pmos (kp=0.002 level=1 vto=-0.4)
.ends inv
.subckt tinv vdd vss I EN O_delay
.subckt inv vdd vss I O_delay
M0 O I vdd vdd pmos_m
M1 O I vss vss nmos_m
R0 O O_delay 0.01kOhm
C0 O_delay vss 0.1pF
.model nmos_m nmos (kp=0.002 level=1 vto=0.4)
.model pmos_m pmos (kp=0.002 level=1 vto=-0.4)
.ends inv
X0 vdd vss EN ENB inv
M0 vp I vdd vdd pmos_m
M1 vn I vss vss nmos_m
M2 O ENB vp vdd pmos_m
M3 O EN vn vss nmos_m
R0 O O_delay 0.02kOhm
C0 O_delay vss 0.2pF
.model nmos_m nmos (kp=0.002 level=1 vto=0.4)
.model pmos_m pmos (kp=0.002 level=1 vto=-0.4)
.ends tinv
X0 vdd vss CLK CLKB inv
X1 vdd vss D CLKB v1 tinv
M1 v1 RSTB vdd vdd pmos_m
X2 vdd vss v1 v1_b inv
X3 vdd vss v1_b CLK v1 tinv
X4 vdd vss v1_b CLK v2 tinv
M2 v2 RSTB vdd vdd pmos_m
X5 vdd vss v2 Q inv
X6 vdd vss Q CLKB v2 tinv
.model nmos_m nmos (kp=0.002 level=1 vto=0.4)
.model pmos_m pmos (kp=0.002 level=1 vto=-0.4)
.ends d_flip_flop_with_rst
.subckt nand vdd vss A B O_delay
M0 O A vdd vdd pmos_m
M1 O B vdd vdd pmos_m
M2 O A v1 vss nmos_m
M3 v1 B vss vss nmos_m
R0 O O_delay 0.04kOhm
C0 O_delay vss 0.4pF
.model nmos_m nmos (kp=0.002 level=1 vto=0.4)
.model pmos_m pmos (kp=0.002 level=1 vto=-0.4)
.ends nand
X0 vdd vss vdd clk_ref rstb UP d_flip_flop_with_rst
X1 vdd vss vdd clk_fb rstb DN d_flip_flop_with_rst
X2 vdd vss UP DN rstb nand
.ends pfd
.subckt charge_pump vdd vss up dn vctrl
.subckt inv vdd vss I O_delay
M0 O I vdd vdd pmos_m
M1 O I vss vss nmos_m
R0 O O_delay 0.01kOhm
C0 O_delay vss 0.1pF
.model nmos_m nmos (kp=0.0012000000000000001 level=1 vto=0.4)
.model pmos_m pmos (kp=0.0012000000000000001 level=1 vto=-0.4)
.ends inv
I1 vdd vn1 300uA
X0 vdd vss dn dn_inv inv
M1 vp1 vp1 vdd vdd pmos_m2
M4 m4_d dn_inv vdd vdd pmos_m
M6 vctrl vp1 m4_d vdd pmos_m
M8 vn1 vn1 vss vss nmos_m2
M9 vp1 vn1 vss vss nmos_m2
M12 m12_d up vss vss nmos_m
M14 vctrl vn1 m12_d vss nmos_m
.model nmos_m nmos (kp=0.0012000000000000001 level=1 vto=0.4)
.model pmos_m pmos (kp=0.0012000000000000001 level=1 vto=-0.4)
.model nmos_m2 nmos (kp=0.012 level=1 vto=0.4)
.model pmos_m2 pmos (kp=0.012 level=1 vto=-0.4)
.ends charge_pump
.subckt loop_filter vss i o
R0 i o 0.1kOhm
R1 o c1_up 3kOhm
C1 c1_up vss 50pF
C2 o vss 0.5pF
.ends loop_filter
.subckt ring_vco vdd vss vctrl clk_p clk_n clk_p_45 clk_n_45 clk_p_90 clk_n_90 clk_p_135 clk_n_135
.subckt delay_line vdd vss in_p in_n vctrl out_p out_n
.subckt inv vdd vss I O_delay
M0 O I vdd vdd pmos_m
M1 O I vss vss nmos_m
R0 O O_delay 0.01kOhm
C0 O_delay vss 0.1pF
.model nmos_m nmos (kp=0.0004 level=1 vto=0.4)
.model pmos_m pmos (kp=0.0004 level=1 vto=-0.4)
.ends inv
X0 vp1 vss in_p out_n inv
M0 vp1 vctrl vdd vdd pmos_m
X1 vp2 vss in_n out_p inv
M1 vp2 vctrl vdd vdd pmos_m
X2 vdd vss out_p out_n inv
X3 vdd vss out_n out_p inv
.model nmos_m nmos (kp=0.0004 level=1 vto=0.4)
.model pmos_m pmos (kp=0.0004 level=1 vto=-0.4)
.ends delay_line
X1 vdd vss clk_p clk_n vctrl clk_p_45 clk_n_45 delay_line
X2 vdd vss clk_p_45 clk_n_45 vctrl clk_p_90 clk_n_90 delay_line
X3 vdd vss clk_p_90 clk_n_90 vctrl clk_p_135 clk_n_135 delay_line
X4 vdd vss clk_p_135 clk_n_135 vctrl clk_n clk_p delay_line
.ends ring_vco
X0 vdd vss clk_ref clk_p UP DN pfd
X1 vdd vss UP DN vctrl charge_pump
X2 vss vctrl vctrl_delay loop_filter
X3 vdd vss vctrl_delay clk_p clk_n clk_p_45 clk_n_45 clk_p_90 clk_n_90 clk_p_135 clk_n_135 ring_vco
.model nmos_m nmos (kp=0.0004 level=1 vto=0.4)
.model pmos_m pmos (kp=0.0004 level=1 vto=-0.4)
.ends pll
.subckt ac_24_pll clk_ref clk_p
VVDD vdd 0 1V
X0 vdd 0 clk_ref UP DN vctrl clk_p clk_n clk_p_45 clk_n_45 clk_p_90 clk_n_90 clk_p_135 clk_n_135 pll
.ends ac_24_pll
.end
