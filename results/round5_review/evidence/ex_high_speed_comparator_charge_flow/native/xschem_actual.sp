** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/ex_high_speed_comparator_charge_flow/native/bundle/ex_high_speed_comparator_charge_flow.sch
.subckt ex_high_speed_comparator_charge_flow clk vcc vin vip von vop vss
*.PININFO clk:B vcc:B vin:B vip:B von:B vop:B vss:B
mp11 vop vip_o vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mp10 vip_o clk vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mp6 vip_o vin_o vcc vcc p nfin=6 nf=2 l=14e-9 m=4
mp5 vin_o vip_o vcc vcc p nfin=6 nf=2 l=14e-9 m=4
mp9 vin_o clk vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mp12 von vin_o vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mp8 vip_d clk vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mn4 vip_o vin_o vip_d vss n nfin=6 nf=2 l=14e-9 m=8
mn3 vin_o vip_o vin_d vss n nfin=6 nf=2 l=14e-9 m=8
mp7 vin_d clk vcc vcc p nfin=6 nf=2 l=14e-9 m=1
mn2 vip_d vip vcom vss n nfin=6 nf=2 l=14e-9 m=16
mn1 vin_d vin vcom vss n nfin=6 nf=2 l=14e-9 m=16
mn13 vop vip_o vss vss n nfin=6 nf=2 l=14e-9 m=1
mn0 vcom clk vss vss n nfin=6 nf=2 l=14e-9 m=8
mn14 von vin_o vss vss n nfin=6 nf=2 l=14e-9 m=1
.ends
.end
