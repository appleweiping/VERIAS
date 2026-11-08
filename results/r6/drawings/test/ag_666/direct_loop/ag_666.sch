v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 190 170 260 170 {}
N 260 170 260 180 {}
N 260 160 260 170 {}
N 260 100 330 100 {}
N 200 100 260 100 {}
N 110 100 140 100 {}
C {n2s_gnd_named_pin.sym} 260 180 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 110 100 0 0 {name=n2s_p1 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 330 100 0 1 {name=n2s_p2 lab=VOUT1 sim_pinnumber=3}
C {n2s_res_h.sym} 140 90 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_diode_v_fv.sym} 250 100 0 0 {name=D0 model=diode format="@name @@a @@k @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 190 170 0 0 {name=n2s_n4 lab=VSS}
