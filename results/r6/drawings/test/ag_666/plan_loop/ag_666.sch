v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 220 360 220 {}
N 310 210 310 220 {}
N 280 210 310 210 {}
N 280 210 280 220 {}
N 280 110 280 210 {}
N 150 110 280 110 {}
N 50 110 90 110 {}
N 280 280 280 290 {}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 110 0 0 {name=p2 lab=VIN1 sim_pinnumber=2}
C {n2s_opin.sym} 360 220 0 1 {name=p3 lab=VOUT1 sim_pinnumber=3}
C {n2s_res_h.sym} 90 100 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_diode_v_fv.sym} 270 220 0 0 {name=D0 model=diode format="@name @@a @@k @model" n2s_t1="" n2s_t2="" n2s_t3=""}
