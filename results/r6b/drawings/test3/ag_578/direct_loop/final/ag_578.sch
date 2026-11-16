v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 220 340 220 {}
N 150 60 210 60 {}
N 130 190 170 190 {}
N 310 140 310 160 {}
N 210 140 250 140 {}
N 210 140 210 160 {}
N 210 120 210 140 {}
C {n2s_vdd_pin.sym} 210 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 210 220 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 130 190 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_ind_v__t1.sym} 200 60 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos_bs3__t1.sym} 170 160 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 250 130 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 300 160 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 310 220 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 150 60 0 0 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 340 220 0 1 {name=n2s_n6 lab=VSS}
