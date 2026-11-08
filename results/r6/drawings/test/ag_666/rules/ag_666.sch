v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 190 110 {}
N 160 110 160 140 {}
N 120 140 160 140 {}
N 120 140 120 220 {}
N 150 110 160 110 {}
N 50 110 90 110 {}
N 120 280 120 290 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 50 110 0 0 {name=p2 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 190 110 0 1 {name=p3 lab=VOUT1 sim_pinnumber=3}
C {n2s_res_h.sym} 90 100 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_diode_v_fv.sym} 110 220 0 0 {name=D0 model=diode format="@name @@a @@k @model" n2s_t1="" n2s_t2="" n2s_t3=""}
