* high_speed_comparator_charge_flow
mn0 vcom clk vss vss NMOS
mn1 vin_d vin vcom vss NMOS
mn2 vip_d vip vcom vss NMOS
mn3 vin_o vip_o vin_d vss NMOS
mn4 vip_o vin_o vip_d vss NMOS
mp5 vin_o vip_o vcc vcc PMOS
mp6 vip_o vin_o vcc vcc PMOS
mp7 vin_d clk vcc vcc PMOS
mp8 vip_d clk vcc vcc PMOS
mp9 vin_o clk vcc vcc PMOS
mp10 vip_o clk vcc vcc PMOS
mp11 vop vip_o vcc vcc PMOS
mn13 vop vip_o vss vss NMOS
mp12 von vin_o vcc vcc PMOS
mn14 von vin_o vss vss NMOS
.end
