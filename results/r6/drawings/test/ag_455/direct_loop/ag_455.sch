v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 230 340 300 {}
N 310 230 340 230 {}
N 340 300 380 300 {}
N 310 300 340 300 {}
N 310 260 310 300 {}
N 310 40 380 40 {}
N 220 170 240 170 {}
N 140 170 180 170 {}
N 220 230 270 230 {}
N 110 230 220 230 {}
N 220 200 220 230 {}
N 310 120 380 120 {}
N 220 120 310 120 {}
N 220 120 220 140 {}
N 310 120 310 200 {}
N 310 100 310 120 {}
C {n2s_vdd_pin.sym} 310 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 310 300 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 110 230 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 380 120 0 1 {name=n2s_p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 140 170 0 0 {name=n2s_p5 lab=VB1 sim_pinnumber=5}
C {n2s_res_v.sym} 300 40 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 270 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 180 140 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 240 170 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 380 40 0 1 {name=n2s_n7 lab=VDD}
C {n2s_lab.sym} 380 300 0 1 {name=n2s_n8 lab=VSS}
